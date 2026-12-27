from datetime import datetime

from django.conf import settings
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import generics, serializers
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import asaas_payments, bookings, paypal
from .care_views import Conflict
from .models import CareRelationship, Consultation, ConsultationCompletion, ConsultationEvent
from .serializers import StrictInputSerializer


class IntegrationPending(APIException):
    status_code = 503
    default_detail = "Integração pendente. Não há cobrança nem sala de vídeo disponível."


class BookingInput(StrictInputSerializer):
    professional = serializers.IntegerField(min_value=1)
    starts_at = serializers.DateTimeField()
    policy_version = serializers.ChoiceField(choices=[bookings.POLICY_VERSION])


class ChangeInput(StrictInputSerializer):
    revision = serializers.IntegerField(min_value=1)


class ContactConsentInput(ChangeInput):
    decision = serializers.ChoiceField(choices=["allow", "revoke"])


class RescheduleInput(ChangeInput):
    starts_at = serializers.DateTimeField()


class OutcomeInput(ChangeInput):
    outcome = serializers.ChoiceField(
        choices=["completed", "patient_absent", "professional_absent"],
    )
    actual_ended_at = serializers.CharField(required=False, max_length=40)

    def validate_actual_ended_at(self, value):
        try:
            parsed = datetime.fromisoformat(value)
            if timezone.is_naive(parsed):
                raise ValueError
        except ValueError:
            raise serializers.ValidationError('Informe data e hora com fuso explícito.') from None
        return parsed

    def validate(self, attrs):
        if attrs['outcome'] == 'completed' and 'actual_ended_at' not in attrs:
            raise serializers.ValidationError({'actual_ended_at': 'Informe o término efetivo.'})
        if attrs['outcome'] != 'completed' and 'actual_ended_at' in attrs:
            raise serializers.ValidationError({'actual_ended_at': 'Ausência não é realização.'})
        return attrs


class CompletionOutput(serializers.ModelSerializer):
    class Meta:
        model = ConsultationCompletion
        fields = ('ended_at', 'recorded_at')


class EventOutput(serializers.ModelSerializer):
    class Meta:
        model = ConsultationEvent
        fields = ("kind", "starts_at", "ends_at", "revision", "created_at")


class ConsultationOutput(serializers.ModelSerializer):
    completion = CompletionOutput(read_only=True, allow_null=True)
    professional_name = serializers.CharField(source="professional.display_name")
    professional_id = serializers.IntegerField(source="professional.pk")
    patient_name = serializers.CharField(source="patient.full_name")
    status = serializers.SerializerMethodField()
    events = EventOutput(many=True, read_only=True)
    paypal_checkout_started = serializers.SerializerMethodField()
    asaas_checkout_started = serializers.SerializerMethodField()
    checkout_provider = serializers.SerializerMethodField()
    patient_contact_allowed = serializers.SerializerMethodField()
    contact_opens_at = serializers.SerializerMethodField()
    asaas_financial_status = serializers.SerializerMethodField()
    payment_status = serializers.SerializerMethodField()

    def get_payment_status(self, obj):
        if self.get_asaas_financial_status(obj) in ("refunded", "review"):
            return "review"
        return obj.payment_status

    def get_asaas_financial_status(self, obj):
        order = getattr(obj, "asaassandboxpayment", None)
        return order.financial_status if order else None

    def get_patient_contact_allowed(self, obj):
        return bookings.patient_contact_allowed(obj)

    def get_contact_opens_at(self, obj):
        return (obj.starts_at - bookings.CONTACT_LEAD).isoformat()

    def get_paypal_checkout_started(self, obj):
        order = getattr(obj, "paypalsandboxorder", None)
        return bool(order and order.order_id)

    def get_asaas_checkout_started(self, obj):
        return getattr(obj, "asaassandboxpayment", None) is not None

    def get_checkout_provider(self, obj):
        if getattr(obj, "asaassandboxpayment", None) is not None:
            return "asaas-sandbox"
        if getattr(obj, "paypalsandboxorder", None) is not None:
            return "paypal-sandbox"
        return None

    def get_status(self, obj):
        if obj.status == "reserved" and obj.expires_at <= timezone.now():
            return "expired"
        return obj.status

    class Meta:
        model = Consultation
        fields = ("id", "professional_name", "professional_id", "patient_name", "starts_at",
                  "ends_at", "expires_at", "status", "payment_status", "amount_cents",
                  "professional_cents", "currency", "policy_version", "policy_accepted_at",
                  "revision", "needs_review", "events", "paypal_checkout_started",
                  "patient_contact_allowed", "contact_opens_at", "asaas_checkout_started",
                   "checkout_provider", "asaas_financial_status", "completion")


@method_decorator(never_cache, name="dispatch")
class ConsultationListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ConsultationOutput

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        response.data["asaas_pix_available"] = asaas_payments.available()
        return response

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not settings.BOOKINGS_ENABLED:
            raise IntegrationPending("Agendamento de teste não habilitado neste ambiente.")
        if request.user.role not in ("patient", "professional") or not request.user.is_active:
            raise PermissionDenied("Este fluxo é exclusivo para paciente adulto e profissional.")

    def get_queryset(self):
        user = self.request.user
        if user.role == "patient":
            scope = Q(direct_patient__account=user) | Q(relationship__patient__account=user)
        else:
            scope = (Q(direct_professional__user=user) | Q(relationship__professional__user=user))
            scope &= Q(payment_status__in=["paid", "refund_requested"]) & ~Q(status="reserved")
        return Consultation.objects.filter(scope).select_related(
            "direct_patient", "direct_professional",
            "relationship__patient", "relationship__professional", "paypalsandboxorder",
            "asaassandboxpayment", "completion",
        ).prefetch_related("events")

    def post(self, request):
        if request.user.role != "patient":
            raise PermissionDenied("A reserva deve ser feita pelo paciente adulto.")
        serializer = BookingInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        row, created = bookings.reserve(request.user, data["professional"], data["starts_at"])
        return Response(ConsultationOutput(row).data, status=201 if created else 200)


class ConsultationDetailView(ConsultationListView):
    def get(self, request, pk):
        return Response(self.get_serializer(get_object_or_404(self.get_queryset(), pk=pk)).data)

    # Não herda o POST de criação da listagem.
    http_method_names = ["get", "head", "options"]


class ConsultationActionView(ConsultationListView):
    action = "cancel"
    http_method_names = ["post", "options"]

    def post(self, request, pk):
        professional = request.user.role == "professional"
        if (self.action == "outcome" and not professional
                or self.action in ("reschedule", "checkout", "verify-payment", "contact-consent",
                                   "asaas-checkout", "asaas-verify-payment")
                and professional):
            raise PermissionDenied("Esta operação não está disponível para seu perfil.")
        row = get_object_or_404(self.get_queryset(), pk=pk)
        input_type = {"reschedule": RescheduleInput, "outcome": OutcomeInput,
                      "contact-consent": ContactConsentInput,
                      "checkout": StrictInputSerializer, "room": StrictInputSerializer,
                      "contact": StrictInputSerializer, "verify-payment": StrictInputSerializer,
                      "asaas-checkout": StrictInputSerializer,
                      "asaas-verify-payment": StrictInputSerializer}
        serializer = input_type.get(self.action, ChangeInput)(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if self.action == "verify-payment":
            return Response(ConsultationOutput(paypal.verify_payment(row)).data)
        if self.action == "asaas-checkout":
            return Response(asaas_payments.checkout(row))
        if self.action == "asaas-verify-payment":
            return Response(ConsultationOutput(asaas_payments.verify_payment(row)).data)
        if self.action == "contact-consent":
            updated = bookings.change_contact_consent(row, request.user, **data)
            return Response(ConsultationOutput(updated).data)
        if self.action == "contact":
            phone = bookings.whatsapp_contact(row, request.user)
            if not phone:
                raise IntegrationPending("Contato de WhatsApp não cadastrado.")
            return Response({"channel": "whatsapp", "phone": phone})
        if self.action == "checkout":
            if row.status != "reserved" or row.expires_at <= timezone.now():
                raise Conflict("A reserva expirou ou não está aguardando pagamento.")
            return Response(paypal.checkout(row))
        if self.action == "room":
            if row.status != "confirmed" or row.payment_status != "paid" or row.needs_review:
                raise Conflict("Somente uma consulta confirmada pode ter sala de atendimento.")
            check_participants(row)
            # Sem URL compartilhada/pública como substituto de autorização.
            raise IntegrationPending("Provedor de vídeo não configurado. Nenhuma sala criada.")
        if self.action == "outcome":
            row = bookings.record_outcome(row, request.user, data["revision"], data["outcome"],
                                          actual_ended_at=data.get('actual_ended_at'))
        else:
            row = bookings.change_consultation(
                row, request.user, data["revision"], self.action, data.get("starts_at"),
            )
        return Response(ConsultationOutput(row).data)


def check_participants(row):
    link = CareRelationship.objects.filter(
        patient=row.patient, professional=row.professional,
    ).first()
    bookings.require_eligible(row.patient, row.professional, link)
