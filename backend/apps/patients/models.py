import uuid

from django.conf import settings
from django.db import models


class AsaasSandboxCustomer(models.Model):
    """Vínculo financeiro exclusivo do Sandbox; nunca contém o CPF em claro."""

    patient = models.OneToOneField('Patient', on_delete=models.PROTECT)
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    customer_id = models.CharField(max_length=128, unique=True, null=True, editable=False)
    status = models.CharField(max_length=12, default='new', choices=[
        ('new', 'Não enviado'), ('creating', 'Criação iniciada'),
        ('uncertain', 'Resultado incerto'), ('rejected', 'Recusado'), ('ready', 'Vinculado'),
    ])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=(models.Q(status='ready', customer_id__isnull=False)
                       & ~models.Q(customer_id='')) | models.Q(
                           status__in=['new', 'creating', 'uncertain', 'rejected'],
                           customer_id__isnull=True,
                       ),
            name='asaas_customer_state_consistent',
        )]


class GuardianProfile(models.Model):
    # Identidade e contato permanecem na conta; nascimento é autodeclarado, não verificado.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    birth_date = models.DateField("nascimento do responsável")
    created_at = models.DateTimeField(auto_now_add=True)


class Patient(models.Model):
    # Registro assistencial separado da conta: não cria login nem prontuário automaticamente.
    full_name = models.CharField("nome completo", max_length=150)
    birth_date = models.DateField("nascimento")
    cpf_digest = models.CharField(max_length=64, null=True, unique=True, editable=False)
    phone = models.CharField(max_length=14, null=True, editable=False)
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


class Consultation(models.Model):
    """Reserva/consulta adulta; não contém prontuário nem dados de cartão."""

    # Registros anteriores continuam referenciando o par clínico original.
    relationship = models.ForeignKey(CareRelationship, on_delete=models.PROTECT, null=True)
    direct_patient = models.ForeignKey(Patient, on_delete=models.PROTECT, null=True)
    direct_professional = models.ForeignKey(
        "professionals.Professional", on_delete=models.PROTECT, null=True,
    )

    @property
    def patient(self):
        return self.relationship.patient if self.relationship_id else self.direct_patient

    @property
    def professional(self):
        return self.relationship.professional if self.relationship_id else self.direct_professional

    @staticmethod
    def for_patient(patient):
        return models.Q(direct_patient=patient) | models.Q(relationship__patient=patient)

    @staticmethod
    def for_professional(profile):
        return (models.Q(direct_professional=profile)
                | models.Q(relationship__professional=profile))

    checkout_reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    blocked_until = models.DateTimeField()
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=24, default="reserved", choices=[
        ("reserved", "Reserva temporária"), ("confirmed", "Confirmada"),
        ("cancelled", "Cancelada"), ("completed", "Realizada"),
        ("patient_absent", "Ausência do paciente"),
        ("professional_absent", "Ausência da profissional"),
    ])
    payment_status = models.CharField(max_length=24, default="not_configured", choices=[
        ("not_configured", "Integração pendente"), ("paid", "Recebido"),
        ("review", "Conciliação pendente"), ("refund_requested", "Reembolso solicitado"),
    ])
    amount_cents = models.PositiveIntegerField(default=10000, editable=False)
    professional_cents = models.PositiveIntegerField(default=4000, editable=False)
    currency = models.CharField(max_length=3, default="BRL", editable=False)
    policy_version = models.CharField(max_length=20, editable=False)
    policy_accepted_at = models.DateTimeField(auto_now_add=True)
    revision = models.PositiveIntegerField(default=1, editable=False)
    needs_review = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-starts_at", "-pk")
        permissions = [
            ('view_consultation_queue', 'Pode consultar pendências operacionais de consultas'),
        ]
        indexes = [models.Index(fields=("status", "starts_at"), name="consultation_occupied")]
        constraints = [
            models.CheckConstraint(condition=(
                models.Q(relationship__isnull=False, direct_patient__isnull=True,
                         direct_professional__isnull=True)
                | models.Q(relationship__isnull=True, direct_patient__isnull=False,
                           direct_professional__isnull=False)
            ), name="consultation_single_participant_pair"),
            models.CheckConstraint(condition=(models.Q(ends_at__gt=models.F("starts_at"))
                                              & models.Q(blocked_until__gte=models.F("ends_at"))),
                                   name="consultation_valid_interval"),
            models.CheckConstraint(condition=models.Q(
                professional_cents__lte=models.F("amount_cents"), revision__gte=1,
            ), name="consultation_valid_amount_revision"),
            models.CheckConstraint(condition=models.Q(status__in=[
                "reserved", "confirmed", "cancelled", "completed", "patient_absent",
                "professional_absent",
            ]), name="consultation_valid_status"),
            models.CheckConstraint(condition=(~models.Q(status__in=["confirmed", "completed"])
                                              | models.Q(payment_status="paid")),
                                   name="consultation_confirmation_requires_payment"),
        ]


class ConsultationEvent(models.Model):
    consultation = models.ForeignKey(Consultation, on_delete=models.PROTECT, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    kind = models.CharField(max_length=32)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    revision = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "pk")


class PaymentReceipt(models.Model):
    """Entrada normalizada por adaptador confiável, nunca pelo navegador."""

    consultation = models.ForeignKey(
        Consultation, on_delete=models.PROTECT, related_name="receipts",
    )
    provider = models.CharField(max_length=40)
    payment_id = models.CharField(max_length=150)
    amount_cents = models.PositiveIntegerField()
    currency = models.CharField(max_length=3)
    paid_at = models.DateTimeField()
    result = models.CharField(max_length=12, choices=[("confirmed", "Confirmado"),
                                                        ("review", "Análise pendente")])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("provider", "payment_id"),
                                                 name="unique_provider_receipt")]


class PayPalSandboxOrder(models.Model):
    """Somente identificadores de sandbox; nunca payload, credencial ou dados do pagador."""

    consultation = models.OneToOneField(Consultation, on_delete=models.PROTECT)
    order_id = models.CharField(max_length=64, unique=True, null=True, blank=True)
    capture_key = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)


class AsaasSandboxPayment(models.Model):
    """Intenção durável antes do POST. Sem payload, documento ou dados do paciente."""

    consultation = models.OneToOneField(Consultation, on_delete=models.PROTECT)
    customer_id = models.CharField(max_length=128, editable=False)
    payment_id = models.CharField(max_length=128, unique=True, null=True, editable=False)
    due_date = models.DateField(editable=False)
    creation_started_at = models.DateTimeField(auto_now_add=True)
    # Primeiro RECEIVED verificado no sandbox, não horário bancário da liquidação.
    first_received_at = models.DateTimeField(null=True, editable=False)
    creation_rejected = models.BooleanField(default=False, editable=False)
    financial_status = models.CharField(max_length=20, default="pending", editable=False)
    check_attempts = models.PositiveIntegerField(default=0, editable=False)
    last_checked_at = models.DateTimeField(null=True, editable=False)
    last_check_result = models.CharField(max_length=20, default="", editable=False)
    last_check_source = models.CharField(max_length=20, default="", editable=False)


class AsaasSandboxEvent(models.Model):
    """Deduplicação de notificações; nunca armazena o corpo ou credenciais."""

    event_id = models.CharField(max_length=128, unique=True)
    payment = models.ForeignKey(AsaasSandboxPayment, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class ConsultationCompletion(models.Model):
    """Declaração inicial auditável; sem edição pelo endpoint de desfecho."""

    consultation = models.OneToOneField(
        Consultation, on_delete=models.PROTECT, related_name='completion',
    )
    ended_at = models.DateTimeField(editable=False)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    recorded_at = models.DateTimeField(auto_now_add=True)
    consultation_revision = models.PositiveIntegerField(editable=False)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=models.Q(ended_at__lte=models.F('recorded_at')),
            name='completion_not_in_future',
        )]


class RemunerationPeriod(models.Model):
    """Referência do ciclo; encerramento auditável em RemunerationClosure."""

    professional = models.ForeignKey('professionals.Professional', on_delete=models.PROTECT)
    starts_at = models.DateTimeField(editable=False)
    start_inclusive = models.BooleanField(default=False, editable=False)
    ends_at = models.DateTimeField(editable=False)
    invoice_deadline_at = models.DateTimeField(editable=False)
    expected_payment_date = models.DateField(editable=False)
    closed_at = models.DateTimeField(null=True, editable=False)

    class Meta:
        permissions = [
            ('view_remuneration_finance', 'Pode consultar demonstrativos financeiros'),
            ('close_remuneration_period', 'Pode encerrar períodos de remuneração'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['professional', 'ends_at'],
                                    name='unique_professional_remuneration_period'),
            models.CheckConstraint(
                condition=(models.Q(ends_at__gt=models.F('starts_at'))
                           & models.Q(invoice_deadline_at__gt=models.F('ends_at'))),
                name='remuneration_period_valid_interval',
            ),
            models.CheckConstraint(condition=(models.Q(closed_at__isnull=True)
                                              | models.Q(closed_at__gte=models.F('ends_at'))),
                                   name='remuneration_period_not_closed_early'),
        ]


class RemunerationEntry(models.Model):
    """Valor provisório preservado por conclusão; nunca equivale a repasse liberado."""

    completion = models.OneToOneField(
        ConsultationCompletion, on_delete=models.PROTECT, related_name='remuneration',
    )
    period = models.ForeignKey(RemunerationPeriod, on_delete=models.PROTECT, null=True)
    amount_cents = models.PositiveIntegerField(editable=False)
    currency = models.CharField(max_length=3, default='BRL', editable=False)
    status = models.CharField(max_length=12, choices=[('pending', 'Provisório'),
                                                     ('review', 'Revisão financeira')])
    review_reason = models.CharField(max_length=24, blank=True, choices=[
        ('', 'Sem pendência inicial'), ('late_recording', 'Registrado após fechamento'),
        ('financial_alert', 'Alerta financeiro'), ('before_calendar', 'Anterior ao calendário'),
    ])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(currency='BRL'),
                                   name='remuneration_currency_brl'),
            models.CheckConstraint(condition=(
                models.Q(status='pending', review_reason='', period__isnull=False)
                | models.Q(status='review', review_reason__in=[
                    'late_recording', 'financial_alert', 'before_calendar',
                ])
            ), name='remuneration_valid_initial_state'),
            models.CheckConstraint(condition=(
                models.Q(review_reason='before_calendar', period__isnull=True)
                | (~models.Q(review_reason='before_calendar') & models.Q(period__isnull=False))
            ), name='remuneration_requires_matching_period'),
        ]


class RemunerationClosure(models.Model):
    """Snapshot de conferência, não saldo liberado. Sem edição ou exclusão na API."""

    period = models.OneToOneField(RemunerationPeriod, on_delete=models.PROTECT,
                                  related_name='closure')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    included_count = models.PositiveIntegerField(editable=False)
    included_cents = models.PositiveBigIntegerField(editable=False)
    blocked_count = models.PositiveIntegerField(editable=False)
    blocked_cents = models.PositiveBigIntegerField(editable=False)


class RemunerationClosingItem(models.Model):
    closure = models.ForeignKey(RemunerationClosure, on_delete=models.PROTECT, related_name='items')
    entry = models.OneToOneField(RemunerationEntry, on_delete=models.PROTECT,
                                related_name='closing_item')
    amount_cents = models.PositiveIntegerField(editable=False)
    reason = models.CharField(max_length=24, blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(reason__in=[
            '', 'late_recording', 'financial_alert', 'before_calendar',
        ]), name='closing_item_valid_reason')]
