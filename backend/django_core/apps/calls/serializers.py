"""DRF serializers for CallLog history, internal ingestion, and screen-pop lookup."""

from rest_framework import serializers

from apps.accounts.serializers import UserSummarySerializer

from .models import CallLog


class CallLogSerializer(serializers.ModelSerializer):
    lead_name = serializers.SerializerMethodField()
    representative = UserSummarySerializer(read_only=True)
    handled_by = UserSummarySerializer(read_only=True)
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
            "handled_by",
            "routing_stage",
            "offered_to_ids",
            "routing_timeout_seconds",
            "direction",
            "status",
            "provider",
            "provider_call_id",
            "started_at",
            "answered_at",
            "ended_at",
            "duration_seconds",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_lead_name(self, obj: CallLog) -> str | None:
        return obj.lead.full_name if obj.lead else None

    def get_is_unknown_caller(self, obj: CallLog) -> bool:
        return obj.lead_id is None


class InternalCallEventSerializer(serializers.Serializer):
    """Validates normalized call events forwarded from FastAPI call_gateway."""

    event_id = serializers.UUIDField(required=False)
    provider_event_id = serializers.CharField(max_length=128)
    event_type = serializers.ChoiceField(
        choices=[
            "incoming_call",
            "outgoing_call",
            "call_answered",
            "call_completed",
            "call_rejected",
            "call_failed",
        ]
    )
    provider = serializers.CharField(max_length=64)
    provider_call_id = serializers.CharField(max_length=128)
    direction = serializers.ChoiceField(choices=["inbound", "outbound"])
    from_number = serializers.CharField(max_length=32)
    to_number = serializers.CharField(max_length=32)
    representative_email = serializers.EmailField(required=False, allow_null=True, allow_blank=True)
    occurred_at = serializers.DateTimeField()
    duration_seconds = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    metadata = serializers.DictField(required=False, default=dict)


class InternalEventResultSerializer(serializers.Serializer):
    duplicate = serializers.BooleanField()
    provider_event_id = serializers.CharField()
    call_log_id = serializers.UUIDField()
    call_status = serializers.CharField()
    caller_type = serializers.CharField()
    normalized_phone_number = serializers.CharField()
    representative_id = serializers.UUIDField(required=False, allow_null=True)


class ScreenPopResponseSerializer(serializers.Serializer):
    caller_type = serializers.CharField()
    matched = serializers.BooleanField()
    can_view_lead = serializers.BooleanField()
    lead_id = serializers.UUIDField(allow_null=True)
    caller_name = serializers.CharField()
    phone_number = serializers.CharField()
    email = serializers.EmailField(allow_null=True, allow_blank=True, required=False)
    notes = serializers.CharField(allow_null=True, allow_blank=True, required=False)
    location = serializers.CharField(allow_blank=True)
    pipeline_name = serializers.CharField(allow_null=True)
    pipeline_source = serializers.CharField(allow_null=True)
    lead_status = serializers.CharField(allow_null=True)
    assigned_rep_name = serializers.CharField(allow_null=True)
    recent_call_summary = serializers.CharField(allow_null=True)
    incoming_call_count = serializers.IntegerField(default=0)
    outgoing_call_count = serializers.IntegerField(default=0)
    previous_handlers = serializers.ListField(child=serializers.CharField(), default=list)
    call = serializers.DictField(allow_null=True)
