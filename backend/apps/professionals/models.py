from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models


class Professional(models.Model):
    class ReviewStatus(models.TextChoices):
        PENDING = "pending", "Aguardando análise"
        APPROVED = "approved", "Aprovada"
        SUSPENDED = "suspended", "Suspensa"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    display_name = models.CharField("nome público", max_length=150)
    crp = models.CharField("CRP", max_length=20, unique=True)
    specialty = models.CharField("especialidade", max_length=120)
    approach = models.CharField("abordagem", max_length=150)
    bio = models.TextField("apresentação", max_length=2000, blank=True)
    whatsapp_phone = models.CharField(
        "WhatsApp privado para atendimentos", max_length=16, blank=True, default="",
        validators=[RegexValidator(r"\A\+[1-9][0-9]{7,14}\Z",
                                   "Informe +, código do país, DDD e número, somente dígitos.")],
    )
    review_status = models.CharField(
        "situação", max_length=20, choices=ReviewStatus.choices, default=ReviewStatus.PENDING
    )
    crp_verified_at = models.DateTimeField("CRP ativo verificado em", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    revision = models.PositiveIntegerField("versão do perfil", default=1, editable=False)

    class Meta:
        verbose_name = "profissional"
        verbose_name_plural = "profissionais"
        ordering = ("display_name", "pk")
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(review_status="approved")
                | models.Q(crp_verified_at__isnull=False),
                name="approved_requires_crp_verification",
            )
        ]

    def __str__(self):
        return self.display_name


class ProfessionalReview(models.Model):
    professional = models.ForeignKey(Professional, on_delete=models.PROTECT, related_name='reviews')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    revision = models.PositiveIntegerField()
    previous = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, choices=Professional.ReviewStatus.choices)
    reason = models.CharField(max_length=500)
    crp = models.CharField(max_length=20)
    verified_at = models.DateTimeField(null=True)
    source = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'revisão profissional'
        ordering = ('-revision',)
        default_permissions = ()
        permissions = [
            ('view_review_queue', 'Consultar fila e histórico de revisão profissional'),
            ('decide_review', 'Decidir revisão profissional'),
        ]
        constraints = [models.UniqueConstraint(
            fields=['professional', 'revision'], name='unique_professional_review_revision',
        )]

    @classmethod
    def record(cls, profile, actor, previous, reason, source):
        return cls.objects.create(
            professional=profile, actor=actor, previous=previous, status=profile.review_status,
            revision=profile.revision, reason=reason, crp=profile.crp,
            verified_at=profile.crp_verified_at, source=source,
        )


class SchedulingPreferences(models.Model):
    professional = models.OneToOneField(Professional, on_delete=models.CASCADE)
    session_duration_minutes = models.PositiveSmallIntegerField("duração do atendimento (minutos)")
    break_minutes = models.PositiveSmallIntegerField("intervalo entre atendimentos (minutos)")
    revision = models.PositiveIntegerField(default=1, editable=False)

    class Meta:
        verbose_name = "preferências de agenda"
        verbose_name_plural = "preferências de agenda"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(session_duration_minutes__range=(50, 60)),
                name="session_duration_between_50_and_60",
            ),
            models.CheckConstraint(
                condition=models.Q(break_minutes__range=(15, 30)),
                name="break_between_15_and_30",
            ),
        ]


class AvailabilitySchedule(models.Model):
    professional = models.OneToOneField(Professional, on_delete=models.CASCADE)
    # Documento substituído integralmente pela API, após validação dos campos e sobreposições.
    weekly = models.JSONField(default=list)
    exceptions = models.JSONField(default=list)
    revision = models.PositiveIntegerField(default=1, editable=False)
