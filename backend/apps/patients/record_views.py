"""Registros clínicos exclusivamente de desenvolvimento, sem assinatura ou entrega."""

from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import generics, serializers
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.professionals.models import Professional

from .care_views import Conflict, IsProfessional, eligible
from .models import CareRelationship, ClinicalAddendum, ClinicalDraft, ClinicalDraftEvent
from .serializers import StrictInputSerializer, age_at


class DraftContentInput(StrictInputSerializer):
    occurred_on = serializers.DateField()
    demand = serializers.CharField(max_length=20000, allow_blank=True)
    objectives = serializers.CharField(max_length=20000, allow_blank=True)
    content = serializers.CharField(max_length=20000, allow_blank=True)

    def validate_occurred_on(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("A data de referência não pode estar no futuro.")
        return value

    def validate(self, attrs):
        if not any(attrs[field] for field in ("demand", "objectives", "content")):
            raise serializers.ValidationError("Preencha ao menos um campo do rascunho.")
        return attrs


class DraftCreateInput(DraftContentInput):
    kind = serializers.ChoiceField(choices=ClinicalDraft.Kind.choices)


class DraftUpdateInput(DraftContentInput):
    revision = serializers.IntegerField(min_value=1)


class FinalizeInput(StrictInputSerializer):
    revision = serializers.IntegerField(min_value=1)
    confirm = serializers.BooleanField(required=True)

    def validate_confirm(self, value):
        if not value:
            raise serializers.ValidationError("Confirme a revisão e a preservação do original.")
        return value


class AddendumInput(FinalizeInput):
    reason = serializers.CharField(max_length=2000)
    content = serializers.CharField(max_length=20000)


class AddendumOutput(serializers.ModelSerializer):
    class Meta:
        model = ClinicalAddendum
        fields = ("id", "record", "author", "reason", "content", "revision", "created_at")


class DraftSummary(serializers.ModelSerializer):
    class Meta:
        model = ClinicalDraft
        fields = ("id", "kind", "status", "occurred_on", "author", "revision",
                  "created_at", "updated_at", "finalized_at", "finalized_by")


class DraftOutput(DraftSummary):
    class Meta(DraftSummary.Meta):
        fields = (*DraftSummary.Meta.fields, "demand", "objectives", "content",
                  "patient_name_at_finalization", "birth_date_at_finalization",
                  "professional_name_at_finalization", "crp_at_finalization")


@method_decorator(never_cache, name="dispatch")
class DraftAccess(generics.GenericAPIView):
    permission_classes = [IsAuthenticated, IsProfessional]
    serializer_class = DraftSummary

    def authorize(self, request, pk, *, write=False):
        if not settings.CLINICAL_DRAFTS_ENABLED:
            raise NotFound("Rascunhos clínicos indisponíveis neste ambiente.")
        # Ordem compartilhada com aceite/encerramento: perfil -> vínculo -> registro.
        profile = get_object_or_404(Professional.objects.select_for_update(), user=request.user)
        link = get_object_or_404(
            CareRelationship.objects.select_for_update(), pk=pk, professional=profile,
            status__in=["active", "closed"],
        )
        if not eligible(profile):
            raise PermissionDenied("Acesso clínico indisponível. Solicite revisão profissional.")
        patient = link.patient
        if (patient.account_id is None or patient.account.role != "patient"
                or not patient.account.is_active
                or age_at(patient.birth_date, timezone.localdate()) < 18):
            raise PermissionDenied("Este incremento não autoriza prontuário de menores.")
        if write and link.status != "active":
            raise Conflict(
                "O acompanhamento foi encerrado. Os rascunhos estão somente para consulta.",
            )
        return link, profile

    def audit(self, request, link, kind, record=None):
        ClinicalDraftEvent.objects.create(
            relationship=link, record=record, actor=request.user, kind=kind,
            revision=record.revision if record else None,
        )

    def record(self, request, link, record_pk):
        return get_object_or_404(ClinicalDraft.objects.select_for_update(),
                                pk=record_pk, relationship=link, author=request.user)

    def check_revision(self, record, revision):
        if revision != record.revision:
            raise Conflict(
                "Outra versão foi salva. Seu texto não foi sobrescrito; recarregue a versão.",
            )


class DraftListCreateView(DraftAccess):
    @transaction.atomic
    def get(self, request, pk):
        link, profile = self.authorize(request, pk)
        queryset = ClinicalDraft.objects.filter(relationship=link, author=request.user)
        page = self.paginate_queryset(queryset)
        response = self.get_paginated_response(DraftSummary(page, many=True).data)
        response.data["relationship"] = {
            "id": link.pk, "patient_name": link.patient.full_name,
            "birth_date": link.patient.birth_date.isoformat(),
            "professional_name": profile.display_name, "status": link.status,
            "can_write": link.status == "active",
        }
        self.audit(request, link, "listed")
        return response

    @transaction.atomic
    def post(self, request, pk):
        link, _ = self.authorize(request, pk, write=True)
        serializer = DraftCreateInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        record = ClinicalDraft.objects.create(
            relationship=link, author=request.user, **serializer.validated_data,
        )
        self.audit(request, link, "created", record)
        return Response(DraftOutput(record).data, status=201)


class DraftDetailView(DraftAccess):
    @transaction.atomic
    def get(self, request, pk, record_pk):
        link, _ = self.authorize(request, pk)
        record = self.record(request, link, record_pk)
        self.audit(request, link, "read", record)
        return Response(DraftOutput(record).data)

    @transaction.atomic
    def patch(self, request, pk, record_pk):
        link, _ = self.authorize(request, pk, write=True)
        record = self.record(request, link, record_pk)
        if record.status != "draft":
            raise Conflict("Registro finalizado: correções exigem um adendo justificado.")
        serializer = DraftUpdateInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        self.check_revision(record, data.pop("revision"))
        for field, value in data.items():
            setattr(record, field, value)
        record.revision += 1
        record.save(update_fields=[*data, "revision", "updated_at"])
        self.audit(request, link, "updated", record)
        return Response(DraftOutput(record).data)


class RecordFinalizeView(DraftAccess):
    @transaction.atomic
    def post(self, request, pk, record_pk):
        link, profile = self.authorize(request, pk, write=True)
        record = self.record(request, link, record_pk)
        serializer = FinalizeInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.check_revision(record, serializer.validated_data["revision"])
        if record.status != "draft":
            raise Conflict("O registro já foi finalizado. O original não foi alterado.")
        missing = {field: "Preencha este campo antes de finalizar."
                   for field in ("demand", "objectives", "content")
                   if not getattr(record, field).strip()}
        if record.occurred_on > timezone.localdate():
            missing["occurred_on"] = "A data de referência não pode estar no futuro."
        if missing:
            raise serializers.ValidationError(missing)
        record.status = "finalized"
        record.finalized_at = timezone.now()
        record.finalized_by = request.user
        record.patient_name_at_finalization = link.patient.full_name
        record.birth_date_at_finalization = link.patient.birth_date
        record.professional_name_at_finalization = profile.display_name
        record.crp_at_finalization = profile.crp
        record.revision += 1
        record.save(update_fields=[
            "status", "finalized_at", "finalized_by", "revision", "updated_at",
            "patient_name_at_finalization", "birth_date_at_finalization",
            "professional_name_at_finalization", "crp_at_finalization",
        ])
        self.audit(request, link, "finalized", record)
        return Response(DraftOutput(record).data)


class RecordAddendaView(DraftAccess):
    @transaction.atomic
    def get(self, request, pk, record_pk):
        link, _ = self.authorize(request, pk)
        record = self.record(request, link, record_pk)
        page = self.paginate_queryset(record.addenda.all())
        response = self.get_paginated_response(AddendumOutput(page, many=True).data)
        response.data["revision"] = record.revision
        self.audit(request, link, "addenda_read", record)
        return response

    @transaction.atomic
    def post(self, request, pk, record_pk):
        link, _ = self.authorize(request, pk, write=True)
        record = self.record(request, link, record_pk)
        serializer = AddendumInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.check_revision(record, serializer.validated_data["revision"])
        if record.status != "finalized":
            raise Conflict("Adendos são permitidos somente em registros finalizados.")
        record.revision += 1
        # Atualiza só a revisão de concorrência: texto e datas do original são preservados.
        record.save(update_fields=["revision"])
        addendum = ClinicalAddendum.objects.create(
            record=record, author=request.user, revision=record.revision,
            reason=serializer.validated_data["reason"],
            content=serializer.validated_data["content"],
        )
        self.audit(request, link, "amended", record)
        return Response(AddendumOutput(addendum).data, status=201)
