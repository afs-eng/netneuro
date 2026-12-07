from django.contrib.auth import authenticate, login, logout
from django.db import DatabaseError, IntegrityError, connection
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .serializers import CurrentUserSerializer, LoginSerializer, RegistrationSerializer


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
            user = serializer.save()
        except IntegrityError:
            return Response(
                {"detail": "Não foi possível criar a conta com esses dados."}, status=400
            )
        return Response(CurrentUserSerializer(user).data, status=201)


class LoginView(PublicAuthView):
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request=request, **serializer.validated_data)
        if user is None:
            return Response({"detail": "Usuário ou senha inválidos."}, status=400)
        login(request, user)
        return Response(CurrentUserSerializer(user).data)


class LogoutView(PublicAuthView):
    def post(self, request):
        logout(request)
        return Response(status=204)
