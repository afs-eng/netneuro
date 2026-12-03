from django.contrib import admin

from .forms import ProfessionalReviewForm
from .models import Professional


@admin.register(Professional)
class ProfessionalAdmin(admin.ModelAdmin):
    form = ProfessionalReviewForm
    list_display = ("display_name", "crp", "review_status", "crp_verified_at")
    list_filter = ("review_status",)
    search_fields = ("display_name", "crp")
    readonly_fields = ("created_at", "revision")

    def save_model(self, request, obj, form, change):
        if change:
            current = Professional.objects.select_for_update().get(pk=obj.pk)
            obj.revision = current.revision + 1
        super().save_model(request, obj, form, change)
