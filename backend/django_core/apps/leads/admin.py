from django.contrib import admin

from apps.activities.models import LeadActivity

from .models import Lead


class LeadActivityInline(admin.TabularInline):
    model = LeadActivity
    extra = 0
    readonly_fields = ("id", "activity_type", "description", "performed_by", "created_at")
    can_delete = False
    ordering = ("-created_at",)


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "normalized_phone_number",
        "pipeline",
        "status",
        "assigned_to",
        "location",
        "created_at",
    )
    list_filter = ("status", "pipeline", "assigned_to")
    search_fields = ("full_name", "phone_number", "normalized_phone_number", "email", "location")
    readonly_fields = ("id", "normalized_phone_number", "created_at", "updated_at")
    list_select_related = ("pipeline", "assigned_to")
    inlines = [LeadActivityInline]
    ordering = ("-created_at",)
