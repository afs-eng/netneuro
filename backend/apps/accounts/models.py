from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower, Trim
from django.utils import timezone
from django.utils.crypto import salted_hmac


class User(AbstractUser):
    class Role(models.TextChoices):
        PATIENT = "patient", "Paciente"
        GUARDIAN = "guardian", "Responsável"
        PROFESSIONAL = "professional", "Psicóloga"

    role = models.CharField("perfil", max_length=20, choices=Role.choices, default=Role.PATIENT)
    verified_digest = models.CharField(max_length=64, blank=True, editable=False)

    @property
    def email_digest(self):
        value = f'{self.pk}:{self.email}'
        return salted_hmac('mail.address', value, algorithm='sha256').hexdigest()

    @property
    def email_verified(self):
        return bool(self.email and self.verified_digest == self.email_digest)

    # Administração usa is_staff/is_superuser e as permissões do Django.
    # O campo role sozinho nunca deve conceder acesso administrativo ou clínico.

    class Meta(AbstractUser.Meta):
        constraints = [models.UniqueConstraint(
            Lower(Trim("email")), condition=~models.Q(email=""),
            name="accounts_unique_email_normalized",
            violation_error_message="Já existe uma conta com este e-mail.",
        )]


class MailJob(models.Model):
    class ProcessingResult(models.TextChoices):
        REJECTED = 'rejected', 'Recusado pelo provedor'
        EXHAUSTED = 'exhausted', 'Tentativas esgotadas'
        OBSOLETE = 'obsolete', 'Obsoleto ou inelegível'
        SUPERSEDED = 'superseded', 'Substituído por novo código'

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    kind = models.CharField(max_length=32)
    event = models.ForeignKey('patients.ConsultationEvent', null=True, on_delete=models.CASCADE)
    fingerprint = models.CharField(max_length=64)
    created = models.DateTimeField(auto_now_add=True)
    due = models.DateTimeField(default=timezone.now, db_index=True, null=True)
    sent = models.DateTimeField(null=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    failures = models.PositiveSmallIntegerField(default=0)
    processing_result = models.CharField(
        max_length=16, choices=ProcessingResult.choices, blank=True,
        default='', db_default='', editable=False,
    )

    class Meta:
        permissions = [('view_mail_monitor', 'Pode consultar o monitor operacional de e-mails')]
        constraints = [models.UniqueConstraint(
            fields=['user', 'kind', 'event'], name='unique_event_mail',
        )]
