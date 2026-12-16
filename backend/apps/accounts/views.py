from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.db.models import Value
from django.db.models.functions import Lower, Trim
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from rest_framework import serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.patients.serializers import StrictInputSerializer

from .models import MailJob, User
from .notifications import CODE_LIFETIME, code_for, eligible, fingerprint, queue_code
from .serializers import CurrentUserSerializer, LoginSerializer, RegistrationSerializer
from .throttles import LoginIdentityThrottle


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        # Liveness apenas: não afirma que banco, Redis ou integrações estão disponíveis.
        return Response({"status": "ok", "service": "netneuro-api"})


@method_decorator(never_cache, name="dispatch")
class ReadinessView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except DatabaseError:
            # Não incluir mensagens de conexão, usuário, host ou SQL nos logs/resposta.
            return Response({"status": "unavailable"}, status=503)
        return Response({"status": "ok"})


@method_decorator(never_cache, name="dispatch")
class CurrentUserView(APIView):
    def get(self, request):
        return Response(CurrentUserSerializer(request.user).data)


@method_decorator(never_cache, name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class PublicAuthView(APIView):
    # DRF SessionAuthentication checks CSRF only for authenticated users.
    # The explicit decorator also protects anonymous login and registration.
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]


class CsrfView(PublicAuthView):
    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class RegisterView(PublicAuthView):
    throttle_scope = "registration"

    def post(self, request):
        if request.user.is_authenticated:
            return Response({"detail": "Saia da conta antes de criar outra."}, status=400)
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                user = serializer.save()
                queue_code(user, 'verify')
        except IntegrityError:
            return Response(
                {"detail": "Não foi possível criar a conta com esses dados."}, status=400
            )
        return Response(CurrentUserSerializer(user).data, status=201)


class LoginView(PublicAuthView):
    throttle_scope = "login"
    throttle_classes = [ScopedRateThrottle, LoginIdentityThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request=request, **serializer.validated_data)
        if user is None:
            return Response({"detail": "E-mail ou senha inválidos."}, status=400)
        login(request, user)
        return Response(CurrentUserSerializer(user).data)


class LogoutView(PublicAuthView):
    def post(self, request):
        logout(request)
        return Response(status=204)


class EmailCodeInput(StrictInputSerializer):
    email = serializers.EmailField(max_length=254)
    code = serializers.RegexField(r'^[0-9]{8}$', required=False)


class ResetInput(EmailCodeInput):
    password = serializers.CharField(required=False, trim_whitespace=False, max_length=128)

    def validate(self, data):
        if ('code' in data) != ('password' in data):
            raise serializers.ValidationError('Informe o código e a nova senha.')
        return data


class EmailCodeView(PublicAuthView):
    permission_classes = [IsAuthenticated]
    throttle_scope = 'email_code'
    kind = 'verify'
    form = EmailCodeInput

    @transaction.atomic
    def post(self, request):
        if not settings.MAIL_ENABLED:
            return Response({'detail': 'O envio de e-mails está desativado neste ambiente.'},
                            status=409)
        form = self.form(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        accounts = User.objects.select_for_update().annotate(email_key=Lower(Trim('email')))
        if self.kind == 'verify':
            accounts = accounts.filter(pk=request.user.pk)
        user = accounts.filter(email_key=Lower(Value(data['email']))).first()
        if 'code' not in data:
            outcome, wait = queue_code(user, self.kind)
            if self.kind == 'verify':
                messages = {
                    'queued': ('Código colocado na fila de envio. A entrega ainda não está '
                               'confirmada. Confira também o spam. Novo pedido após 60 segundos.'),
                    'minute_limit': (f'Nenhum novo código foi gerado. Aguarde {wait} segundos '
                                     'antes de solicitar outro. '
                                     'O código anterior não foi alterado.'),
                    'hour_limit': (f'Limite de 5 códigos por hora atingido, incluindo envios que '
                                   'falharam. Nenhum novo código foi gerado. '
                                   f'Tente em {wait} segundos.'),
                    'ineligible': 'Recarregue seus dados para conferir o e-mail e sua confirmação.',
                }
                return Response({'status': outcome, 'retry_after': wait,
                                 'detail': messages[outcome]},
                                status=409 if outcome == 'ineligible' else 202)
            return Response(status=202)

        invalid = Response({'detail': 'Código inválido ou expirado. Solicite outro código.'},
                           status=400)
        if not eligible(user, self.kind):
            return invalid
        job = MailJob.objects.select_for_update().filter(
            user=user, kind=self.kind, fingerprint=fingerprint(user), sent__isnull=False,
            created__gt=timezone.now() - CODE_LIFETIME, failures__lt=5,
        ).order_by('-pk').first()
        if not job:
            return invalid
        if not constant_time_compare(code_for(job), data['code']):
            job.failures += 1
            job.save(update_fields=['failures'])
            return invalid
        if self.kind == 'verify':
            user.verified_digest = user.email_digest
            user.save(update_fields=['verified_digest'])
        else:
            try:
                validate_password(data['password'], user)
            except ValidationError as error:
                return Response({'password': error.messages}, status=400)
            user.set_password(data['password'])
            user.save(update_fields=['password'])
        job.delete()
        return Response(status=204)


class PasswordResetView(EmailCodeView):
    permission_classes = [AllowAny]
    kind = 'reset'
    form = ResetInput
