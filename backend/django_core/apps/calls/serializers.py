"""DRF serializers for CallLog records."""

from rest_framework import serializers

from apps.accounts.serializers import UserSummarySerializer

from .models import CallLog


class CallLogSerializer(serializers.ModelSerializer):
    lead_name = serializers.SerializerMethodField()
    representative = UserSummarySerializer(read_only=True)
    is_unknown_caller = serializers.SerializerMethodField()

    class Meta:
        model = CallLog
        fields = [
            "id",
            "lead",
            "lead_name",
            "is_unknown_caller",
            "phone_number",
            "normalized_phone_number",
            "representative",
            "direction",
            "status",
            "provider",
            "provider_call_id",
            "started_at",
            "answered_at",
            "ended_at",
            "duration_seconds",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_lead_name(self, obj: CallLog) -> str | None:
        return obj.lead.full_name if obj.lead else None

    def get_is_unknown_caller(self, obj: CallLog) -> bool:
        return obj.lead_id is None
