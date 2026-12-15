from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import Exists, OuterRef

from apps.patients.models import Patient

from .models import User


@admin.register(User)
class AccountAdmin(UserAdmin):
    service_fields = ("Atendimento", {
        "fields": ("role",),
        "description": "O perfil padrão é Paciente. A função administrativa é definida em "
                       "Permissões e não exige cadastro de paciente.",
    })
    fieldsets = (*UserAdmin.fieldsets, service_fields)
    add_fieldsets = (*UserAdmin.add_fieldsets, service_fields)
    list_display = ("username", "email", "first_name", "last_name", "is_active",
                    "administration", "service_profile")
    list_filter = (*UserAdmin.list_filter, "role")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            has_patient=Exists(Patient.objects.filter(account_id=OuterRef('pk'))),
        )

    @admin.display(description='Acesso administrativo')
    def administration(self, user):
        if not user.is_staff or not user.is_active:
            return 'Sem acesso'
        return 'Administrador (superusuário)' if user.is_superuser else 'Equipe'

    @admin.display(description='Perfil de atendimento')
    def service_profile(self, user):
        if user.role == User.Role.PATIENT and user.is_staff and not user.has_patient:
            return 'Sem cadastro assistencial'
        return user.get_role_display()
