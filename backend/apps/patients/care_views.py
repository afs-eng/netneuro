"""Vínculos de autocadastro adulto; não oferece leitura de prontuário ou cadastro global."""

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import generics, serializers
from rest_framework.exceptions import APIException, NotFound, PermissionDenied
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.professionals.models import Professional

from .models import CareEvent, CareRelationship, Patient
from .serializers import AdultRegistrationInput, PatientContactInput, StrictInputSerializer, age_at


class Conflict(APIException):
    status_code = 409
    default_detail = "O vínculo mudou ou esta operação já foi realizada. Recarregue a lista."


class IsPatient(BasePermission):
    def has_permission(self, request, view):
        return (request.user.is_authenticated and request.user.is_active
                and request.user.role == "patient")


class IsProfessional(BasePermission):
    def has_permission(self, request, view):
        return (request.user.is_authenticated and request.user.is_active
                and request.user.role == "professional")


class AdultInput(StrictInputSerializer):
    full_name = serializers.CharField(max_length=150)
    birth_date = serializers.DateField()

    def validate_birth_date(self, value):
        if age_at(value, timezone.localdate()) < 18:
            raise serializers.ValidationError(
                "Este fluxo é exclusivo para o próprio paciente adulto.",
            )
        return value


class AdultOutput(serializers.ModelSerializer):
    registration_complete = serializers.SerializerMethodField()

    def get_registration_complete(self, obj):
        return bool(obj.cpf_digest and obj.phone)

    class Meta:
        model = Patient
        fields = ("full_name", "birth_date", "created_at", "registration_complete")


class RequestInput(StrictInputSerializer):
    professional = serializers.IntegerField(min_value=1)


class CloseInput(StrictInputSerializer):
    reason = serializers.ChoiceField(choices=CareRelationship.ClosureReason.choices)


class EventOutput(serializers.ModelSerializer):
    class Meta:
        model = CareEvent
        fields = ("kind", "created_at")


class RelationshipOutput(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name")
    professional_name = serializers.CharField(source="professional.display_name")
    events = EventOutput(many=True, read_only=True)

    class Meta:
        model = CareRelationship
        fields = ("id", "patient_name", "professional_id", "professional_name", "status",
                  "created_at", "activated_at", "closure_requested_at", "closed_at",
                  "closure_reason", "events")


def eligible(profile):
    return (profile.review_status == "approved" and profile.crp_verified_at is not None
            and profile.user.is_active and profile.user.role == "professional")


@method_decorator(never_cache, name="dispatch")
class AdultProfileView(APIView):
    permission_classes = [IsAuthenticated, IsPatient]

    def get(self, request):
        profile = Patient.objects.filter(account=request.user).first()
        return Response({"profile": AdultOutput(profile).data if profile else None})

    def patch(self, request):
        try:
            with transaction.atomic():
                user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
                profile = Patient.objects.select_for_update().filter(account=user).first()
                if profile and profile.cpf_digest:
                    raise Conflict("Cadastro já concluído. Atualize a página.")
                form = PatientContactInput if profile else AdultRegistrationInput
                serializer = form(data=request.data)
                serializer.is_valid(raise_exception=True)
                if profile:
                    profile.cpf_digest = serializer.validated_data["cpf_digest"]
                    profile.phone = serializer.validated_data["phone"]
                    profile.save(update_fields=["cpf_digest", "phone"])
                else:
                    name = user.get_full_name()
                    if not name or len(name) > 150:
                        raise Conflict("Solicite a atualização do nome da conta ao suporte.")
                    profile = Patient.objects.create(account=user, full_name=name,
                                                     **serializer.validated_data)
                from .asaas_customers import schedule_registration
                schedule_registration(profile, serializer.billing_cpf)
        except IntegrityError:
            raise Conflict("Não foi possível concluir o cadastro. Confira seus dados.") from None
        return Response(AdultOutput(profile).data)

    @transaction.atomic
    def post(self, request):
        serializer = AdultInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Serializa também a primeira criação; não associa pacientes preexistentes por ID.
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        if Patient.objects.filter(account=request.user).exists():
            raise Conflict("O autocadastro já existe. Recarregue os dados.")
        profile = Patient.objects.create(account=request.user, **serializer.validated_data)
        return Response(AdultOutput(profile).data, status=201)


@method_decorator(never_cache, name="dispatch")
class PatientRelationshipView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsPatient]
    serializer_class = RelationshipOutput

    def get_queryset(self):
        return CareRelationship.objects.filter(patient__account=self.request.user).select_related(
            "patient", "professional",
        ).prefetch_related("events")

    @transaction.atomic
    def post(self, request):
        serializer = RequestInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        patient = Patient.objects.select_for_update().filter(account=request.user).first()
        if patient is None or age_at(patient.birth_date, timezone.localdate()) < 18:
            raise serializers.ValidationError("Complete primeiro seu autocadastro adulto.")
        profile = get_object_or_404(
            Professional.objects.select_for_update(), pk=serializer.validated_data["professional"],
        )
        if not eligible(profile):
            # Não revela cadastros não publicados nem sua situação administrativa.
            raise NotFound("Profissional não disponível para solicitação.")
        if CareRelationship.objects.filter(patient=patient, professional=profile).exists():
            raise Conflict("Já existe solicitação ou vínculo com esta profissional.")
        link = CareRelationship.objects.create(patient=patient, professional=profile)
        CareEvent.objects.create(relationship=link, actor=request.user, kind="requested")
        return Response(RelationshipOutput(link).data, status=201)


@method_decorator(never_cache, name="dispatch")
class ProfessionalRelationshipView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsProfessional]
    serializer_class = RelationshipOutput

    def get_queryset(self):
        return CareRelationship.objects.filter(professional__user=self.request.user).select_related(
            "patient", "professional",
        ).prefetch_related("events")


@method_decorator(never_cache, name="dispatch")
class PatientClosureRequestView(APIView):
    permission_classes = [IsAuthenticated, IsPatient]
    action = "request-closure"

    @transaction.atomic
    def post(self, request, pk):
        link = get_object_or_404(CareRelationship.objects.select_for_update(of=("self",)),
                                 pk=pk, patient__account=request.user)
        serializer = StrictInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if self.action == "withdraw":
            if link.status != "pending":
                raise Conflict()
            link.status = "withdrawn"
            link.save(update_fields=["status"])
            kind = "withdrawn"
        else:
            if link.status != "active" or link.closure_requested_at:
                raise Conflict()
            link.closure_requested_at = timezone.now()
            link.save(update_fields=["closure_requested_at"])
            kind = "closure_requested"
        CareEvent.objects.create(relationship=link, actor=request.user, kind=kind)
        return Response(RelationshipOutput(link).data)


@method_decorator(never_cache, name="dispatch")
class ProfessionalRelationshipActionView(APIView):
    permission_classes = [IsAuthenticated, IsProfessional]
    action = "accept"

    @transaction.atomic
    def post(self, request, pk):
        # Mesmo lock usado na revisão administrativa do perfil, antes do lock do vínculo.
        profile = get_object_or_404(Professional.objects.select_for_update(), user=request.user)
        link = get_object_or_404(CareRelationship.objects.select_for_update(),
                                 pk=pk, professional=profile)
        serializer = (CloseInput if self.action == "close" else StrictInputSerializer)(
            data=request.data,
        )
        serializer.is_valid(raise_exception=True)
        if self.action == "accept":
            if link.status != "pending":
                raise Conflict()
            if not eligible(profile):
                raise PermissionDenied("A aprovação profissional é necessária para aceitar.")
            # Menores e pacientes sem autocadastro não são ativáveis por este fluxo.
            if (link.patient.account_id is None or link.patient.account.role != "patient"
                    or not link.patient.account.is_active
                    or age_at(link.patient.birth_date, timezone.localdate()) < 18):
                raise PermissionDenied("Paciente não elegível para este fluxo de aceite adulto.")
            link.status = "active"
            link.activated_at = timezone.now()
            link.save(update_fields=["status", "activated_at"])
            kind = "accepted"
        else:
            if link.status != "active":
                raise Conflict()
            reason = serializer.validated_data["reason"]
            if reason == "patient_request" and not link.closure_requested_at:
                raise serializers.ValidationError("Não há solicitação de encerramento do paciente.")
            link.status = "closed"
            link.closed_at = timezone.now()
            link.closure_reason = reason
            link.save(update_fields=["status", "closed_at", "closure_reason"])
            kind = "closed"
        CareEvent.objects.create(relationship=link, actor=request.user, kind=kind)
        return Response(RelationshipOutput(link).data)
