from django.contrib import admin

from .models import Professional


@admin.register(Professional)
class ProfessionalAdmin(admin.ModelAdmin):
    list_display = ("display_name", "crp", "review_status", "crp_verified_at")
    list_filter = ("review_status",)
    search_fields = ("display_name", "crp")
    readonly_fields = ("created_at",)
