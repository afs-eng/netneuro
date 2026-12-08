from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower, Trim


class User(AbstractUser):
    class Role(models.TextChoices):
        PATIENT = "patient", "Paciente"
        GUARDIAN = "guardian", "Responsável"
        PROFESSIONAL = "professional", "Psicóloga"

    role = models.CharField("perfil", max_length=20, choices=Role.choices, default=Role.PATIENT)

    # Administração usa is_staff/is_superuser e as permissões do Django.
    # O campo role sozinho nunca deve conceder acesso administrativo ou clínico.

    class Meta(AbstractUser.Meta):
        constraints = [models.UniqueConstraint(
            Lower(Trim("email")), condition=~models.Q(email=""),
            name="accounts_unique_email_normalized",
            violation_error_message="Já existe uma conta com este e-mail.",
        )]
