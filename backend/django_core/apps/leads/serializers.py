"""DRF serializers for Lead list and detail endpoints."""

from rest_framework import serializers

from apps.accounts.serializers import UserSummarySerializer
from apps.pipelines.serializers import PipelineSerializer

from .models import Lead


class LeadListSerializer(serializers.ModelSerializer):
    pipeline_name = serializers.CharField(source="pipeline.name", read_only=True)
    assigned_to = UserSummarySerializer(read_only=True)

    class Meta:
        model = Lead
        fields = [
            "id",
            "full_name",
            "phone_number",
            "normalized_phone_number",
            "email",
            "location",
            "pipeline",
            "pipeline_name",
            "assigned_to",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class LeadDetailSerializer(serializers.ModelSerializer):
    pipeline = PipelineSerializer(read_only=True)
    assigned_to = UserSummarySerializer(read_only=True)
    activity_count = serializers.IntegerField(read_only=True, default=0)
    call_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Lead
        fields = [
            "id",
            "full_name",
            "phone_number",
            "normalized_phone_number",
            "email",
            "location",
            "father_name",
            "mother_name",
            "pipeline",
            "assigned_to",
            "status",
            "notes",
            "activity_count",
            "call_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
