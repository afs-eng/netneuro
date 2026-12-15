from django.contrib import admin

from .forms import ProfessionalReviewForm
from .models import Professional, ProfessionalReview


@admin.register(Professional)
class ProfessionalAdmin(admin.ModelAdmin):
    form = ProfessionalReviewForm
    list_display = ("display_name", "crp", "review_status", "crp_verified_at")
    list_filter = ("review_status",)
    search_fields = ("display_name", "crp")
    readonly_fields = ("created_at", "revision")

    def has_change_permission(self, request, obj=None):
        return (super().has_change_permission(request, obj)
                and (obj is None or obj.user_id != request.user.pk))

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'user':
            kwargs['queryset'] = db_field.remote_field.model.objects.exclude(pk=request.user.pk)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        if change:
            current = Professional.objects.select_for_update().get(pk=obj.pk)
            obj.revision = current.revision + 1
        super().save_model(request, obj, form, change)
        ProfessionalReview.record(obj, request.user, current.review_status if change else '',
                                  form.cleaned_data['reason'] or 'Cadastro inicial.', 'admin')
