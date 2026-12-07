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
