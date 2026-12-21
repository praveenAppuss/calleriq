from django.contrib import admin

from .models import LeadActivity


@admin.register(LeadActivity)
class LeadActivityAdmin(admin.ModelAdmin):
    list_display = ("activity_type", "lead", "performed_by", "created_at")
    list_filter = ("activity_type", "performed_by")
    search_fields = ("description", "lead__full_name", "lead__normalized_phone_number")
    readonly_fields = ("id", "created_at")
    list_select_related = ("lead", "performed_by")
    ordering = ("-created_at",)
