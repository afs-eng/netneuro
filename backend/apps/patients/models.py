from django.conf import settings
from django.db import models


class GuardianProfile(models.Model):
    # Identidade e contato permanecem na conta; nascimento é autodeclarado, não verificado.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    birth_date = models.DateField("nascimento do responsável")
    created_at = models.DateTimeField(auto_now_add=True)


class Patient(models.Model):
    # Registro assistencial separado da conta: não cria login nem prontuário automaticamente.
    full_name = models.CharField("nome completo", max_length=150)
    birth_date = models.DateField("nascimento")
    created_at = models.DateTimeField(auto_now_add=True)
    # Somente autocadastro adulto explícito; registros de menores permanecem sem conta.
    account = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="patient_profile",
    )


class Responsibility(models.Model):
    class Relationship(models.TextChoices):
        PARENT = "parent", "Mãe ou pai"
        LEGAL_GUARDIAN = "legal_guardian", "Responsável legal"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendente de verificação"

    guardian = models.ForeignKey(GuardianProfile, on_delete=models.PROTECT)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT)
    relationship = models.CharField(
        "vínculo declarado", max_length=20, choices=Relationship.choices,
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=("guardian", "patient"), name="unique_guardian_patient",
        )]


class CareRelationship(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Aguardando aceite"
        ACTIVE = "active", "Ativo"
        CLOSED = "closed", "Encerrado"
        WITHDRAWN = "withdrawn", "Solicitação retirada"

    class ClosureReason(models.TextChoices):
        PATIENT_REQUEST = "patient_request", "Solicitação do paciente"
        PROFESSIONAL_DECISION = "professional_decision", "Decisão profissional"

    patient = models.ForeignKey(Patient, on_delete=models.PROTECT)
    professional = models.ForeignKey("professionals.Professional", on_delete=models.PROTECT)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    activated_at = models.DateTimeField(null=True, blank=True)
    closure_requested_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closure_reason = models.CharField(max_length=24, choices=ClosureReason.choices, blank=True)

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [
            models.UniqueConstraint(fields=("patient", "professional"), name="unique_care_pair"),
            models.CheckConstraint(condition=(
                models.Q(status__in=["pending", "withdrawn"],
                         activated_at__isnull=True, closed_at__isnull=True,
                         closure_requested_at__isnull=True, closure_reason="")
                | models.Q(status="active", activated_at__isnull=False, closed_at__isnull=True,
                           closure_reason="")
                | (models.Q(status="closed", activated_at__isnull=False, closed_at__isnull=False)
                   & models.Q(closure_reason__in=["patient_request", "professional_decision"]))
            ), name="care_state_consistent"),
            models.CheckConstraint(condition=(
                ~models.Q(closure_reason="patient_request")
                | models.Q(closure_requested_at__isnull=False)
            ), name="care_patient_closure_requires_request"),
        ]


class CareEvent(models.Model):
    class Kind(models.TextChoices):
        REQUESTED = "requested", "Solicitado"
        ACCEPTED = "accepted", "Aceito"
        CLOSURE_REQUESTED = "closure_requested", "Encerramento solicitado"
        CLOSED = "closed", "Encerrado"
        WITHDRAWN = "withdrawn", "Solicitação retirada"

    relationship = models.ForeignKey(
        CareRelationship, on_delete=models.PROTECT, related_name="events",
    )
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    kind = models.CharField(max_length=24, choices=Kind.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "pk")
        constraints = [models.UniqueConstraint(
            fields=("relationship", "kind"), name="unique_care_transition_event",
        )]


class ClinicalDraft(models.Model):
    """Registro clínico interno; nome histórico preservado para não duplicar prontuários."""

    class Kind(models.TextChoices):
        ANAMNESIS = "anamnesis", "Anamnese"
        EVOLUTION = "evolution", "Evolução"

    relationship = models.ForeignKey(CareRelationship, on_delete=models.PROTECT)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    status = models.CharField(max_length=12, default="draft", editable=False)
    finalized_at = models.DateTimeField(null=True, editable=False)
    finalized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True,
        related_name="finalized_clinical_records", editable=False,
    )
    patient_name_at_finalization = models.CharField(max_length=150, blank=True, editable=False)
    birth_date_at_finalization = models.DateField(null=True, editable=False)
    professional_name_at_finalization = models.CharField(max_length=150, blank=True, editable=False)
    crp_at_finalization = models.CharField(max_length=20, blank=True, editable=False)
    occurred_on = models.DateField("data de referência clínica")
    demand = models.TextField("demanda", max_length=20000, blank=True)
    objectives = models.TextField("objetivos", max_length=20000, blank=True)
    content = models.TextField("registro", max_length=20000, blank=True)
    revision = models.PositiveIntegerField(default=1, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-occurred_on", "-pk")
        constraints = [
            models.CheckConstraint(condition=(
                models.Q(status="draft", finalized_at__isnull=True, finalized_by__isnull=True,
                         patient_name_at_finalization="", birth_date_at_finalization__isnull=True,
                         professional_name_at_finalization="", crp_at_finalization="")
                | (models.Q(status="finalized", finalized_at__isnull=False,
                            finalized_by__isnull=False,
                            finalized_by=models.F("author"),
                            birth_date_at_finalization__isnull=False)
                   & ~models.Q(patient_name_at_finalization="")
                   & ~models.Q(professional_name_at_finalization="")
                   & ~models.Q(crp_at_finalization="")
                   & ~models.Q(demand="") & ~models.Q(objectives="") & ~models.Q(content=""))
            ), name="clinical_finalization_consistent"),
            models.CheckConstraint(condition=models.Q(revision__gte=1),
                                   name="clinical_revision_gte1"),
            models.CheckConstraint(condition=models.Q(kind__in=["anamnesis", "evolution"]),
                                   name="clinical_draft_valid_kind"),
        ]


class ClinicalDraftEvent(models.Model):
    """Metadados de acesso/gravação; não contém cópia de texto clínico."""

    relationship = models.ForeignKey(CareRelationship, on_delete=models.PROTECT)
    record = models.ForeignKey(ClinicalDraft, on_delete=models.PROTECT, null=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    kind = models.CharField(max_length=12, choices=[
        ("listed", "Lista consultada"), ("read", "Rascunho consultado"),
        ("created", "Rascunho criado"), ("updated", "Rascunho atualizado"),
        ("finalized", "Registro finalizado"), ("amended", "Adendo incluído"),
        ("addenda_read", "Adendos consultados"),
    ])
    revision = models.PositiveIntegerField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ClinicalAddendum(models.Model):
    """Correção anexada ao original, sem endpoint de edição, exclusão ou retrodatação."""

    record = models.ForeignKey(ClinicalDraft, on_delete=models.PROTECT, related_name="addenda")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.TextField(max_length=2000)
    content = models.TextField(max_length=20000)
    revision = models.PositiveIntegerField(editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "pk")
        constraints = [
            models.UniqueConstraint(fields=("record", "revision"), name="unique_record_addendum"),
            models.CheckConstraint(condition=models.Q(revision__gte=3),
                                   name="addendum_revision_gte3"),
            models.CheckConstraint(condition=~models.Q(reason="") & ~models.Q(content=""),
                                   name="addendum_requires_reason_content"),
        ]
