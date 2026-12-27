from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .asaas import sandbox_enabled
from .asaas_customers import ensure_customer
from .care_views import IsPatient
from .models import AsaasSandboxCustomer, Patient
from .serializers import PatientContactInput, StrictInputSerializer


class CustomerInput(StrictInputSerializer):
    cpf = serializers.RegexField(r'^(?:[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2})$',
                                 required=False, write_only=True, max_length=14)
    validate_cpf = PatientContactInput.validate_cpf


@method_decorator(never_cache, name='dispatch')
class OwnAsaasCustomerView(APIView):
    permission_classes = [IsAuthenticated, IsPatient]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'profile_edit'

    def patient(self, request):
        patient = Patient.objects.filter(account=request.user).first()
        if patient is None:
            raise NotFound('Complete seu cadastro de paciente adulto.')
        return patient

    def get(self, request):
        patient = self.patient(request)
        binding = AsaasSandboxCustomer.objects.filter(patient=patient).first()
        return Response({'environment': 'sandbox', 'enabled': sandbox_enabled(),
                         'status': binding.status if binding else 'missing'})

    def post(self, request):
        patient = self.patient(request)
        form = CustomerInput(data=request.data)
        form.is_valid(raise_exception=True)
        binding = ensure_customer(patient, getattr(form, 'billing_cpf', None))
        return Response({'environment': 'sandbox', 'enabled': True, 'status': binding.status})
