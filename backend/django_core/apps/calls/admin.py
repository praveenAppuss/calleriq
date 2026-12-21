from django.contrib import admin

from .models import CallLog


@admin.register(CallLog)
class CallLogAdmin(admin.ModelAdmin):
    list_display = (
        "normalized_phone_number",
        "lead",
        "direction",
        "status",
        "representative",
        "provider",
        "duration_seconds",
        "started_at",
    )
    list_filter = ("direction", "status", "provider", "representative")
    search_fields = ("phone_number", "normalized_phone_number", "provider_call_id", "lead__full_name")
    readonly_fields = ("id", "normalized_phone_number", "created_at", "updated_at")
    list_select_related = ("lead", "representative")
    date_hierarchy = "started_at"
    ordering = ("-started_at",)
