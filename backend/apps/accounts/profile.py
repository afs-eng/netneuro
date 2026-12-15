import json

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils.crypto import salted_hmac
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.patients.bookings import revoke_on_phone_change
from apps.patients.models import GuardianProfile, Patient
from apps.patients.serializers import StrictInputSerializer, normalize_phone, validate_adult_birth

from .models import MailJob, User
from .notifications import queue_code
from .serializers import CurrentUserSerializer


class ProfileChanges(StrictInputSerializer):
    revision = serializers.CharField(max_length=64)
    current_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    full_name = serializers.CharField(required=False, max_length=150)
    email = serializers.EmailField(required=False, max_length=254)
    birth_date = serializers.DateField(required=False, validators=[validate_adult_birth])
    phone = serializers.CharField(required=False, max_length=24)
    validate_phone = staticmethod(normalize_phone)

    def validate_full_name(self, value):
        parts = value.split()
        if len(parts) < 2:
            raise serializers.ValidationError('Informe nome e sobrenome.')
        return ' '.join(parts)


def profile_data(user, patient, guardian):
    person = patient or guardian
    data = {
        **CurrentUserSerializer(user).data,
        'email_verified': user.email_verified,
        'mail_enabled': settings.MAIL_ENABLED,
        'full_name': patient.full_name if patient else user.get_full_name(),
        'birth_date': person.birth_date.isoformat() if person else None,
        'phone': patient.phone if patient else None,
        'has_patient': patient is not None,
        'has_cpf': bool(patient and patient.cpf_digest),
    }
    data['revision'] = salted_hmac('account.profile', json.dumps(data, sort_keys=True),
                                   algorithm='sha256').hexdigest()
    return data


@method_decorator(never_cache, name='dispatch')
class OwnProfileView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = 'profile_edit'

    def get_throttles(self):
        return [ScopedRateThrottle()] if self.request.method == 'PATCH' else []

    def get(self, request):
        user = request.user
        patient = Patient.objects.filter(account=user).first()
        guardian = GuardianProfile.objects.filter(user=user).first()
        return Response(profile_data(user, patient, guardian))

    def patch(self, request):
        form = ProfileChanges(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            return self.update_self(request.user, form.validated_data)
        except IntegrityError:
            return Response({'detail': 'Não foi possível salvar. Confira o e-mail informado.'},
                            status=400)

    @transaction.atomic
    def update_self(self, account, data):
        user = User.objects.select_for_update().get(pk=account.pk)
        patient = Patient.objects.select_for_update().filter(account=user).first()
        guardian = GuardianProfile.objects.select_for_update().filter(user=user).first()
        if profile_data(user, patient, guardian)['revision'] != data['revision']:
            return Response({'detail': 'O cadastro mudou. Recarregue a página e confira os dados.'},
                            status=409)
        if not user.is_active or not user.check_password(data['current_password']):
            raise serializers.ValidationError({'current_password': 'Senha atual incorreta.'})
        if 'phone' in data and not patient:
            raise serializers.ValidationError('O telefone exige um perfil de paciente.')
        if 'birth_date' in data and not (patient or guardian):
            raise serializers.ValidationError('Complete o cadastro antes de editar o nascimento.')
        if 'full_name' in data:
            user.first_name, user.last_name = data['full_name'].split(' ', 1)
            if patient:
                patient.full_name = data['full_name']
        changed = 'email' in data and data['email'] != user.email
        if changed:
            user.email = data['email']
            user.verified_digest = ''
        user.save(update_fields=['first_name', 'last_name', 'email', 'verified_digest'])
        if changed:
            MailJob.objects.filter(user=user, kind__in=['verify', 'reset']).delete()
            queue_code(user, 'verify')
        if patient:
            if 'phone' in data and data['phone'] != patient.phone:
                revoke_on_phone_change(patient, user)
                patient.phone = data['phone']
            patient.birth_date = data.get('birth_date', patient.birth_date)
            patient.save(update_fields=['full_name', 'birth_date', 'phone'])
        if guardian and 'birth_date' in data:
            guardian.birth_date = data['birth_date']
            guardian.save(update_fields=['birth_date'])
        return Response(profile_data(user, patient, guardian))
