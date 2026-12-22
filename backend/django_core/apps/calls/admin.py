from django.contrib import admin

from .models import CallEvent, CallLog, TelephonyIntegrationConfig


@admin.register(CallEvent)
class CallEventAdmin(admin.ModelAdmin):
    list_display = ("provider", "provider_event_id", "event_type", "call_log", "occurred_at")
    list_filter = ("provider", "event_type")
    search_fields = ("provider_event_id", "call_log__provider_call_id")
    readonly_fields = ("id", "created_at")


@admin.register(TelephonyIntegrationConfig)
class TelephonyIntegrationConfigAdmin(admin.ModelAdmin):
    list_display = ("display_name", "provider", "mode", "is_implemented", "is_enabled", "updated_at")
    list_filter = ("mode", "is_implemented", "is_enabled")
    readonly_fields = ("id", "created_at", "updated_at")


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
