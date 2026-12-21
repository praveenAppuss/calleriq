"""DRF serializers for LeadActivity timeline read and creation endpoints."""

from rest_framework import serializers

from apps.accounts.serializers import UserSummarySerializer

from .models import LeadActivity


class LeadActivitySerializer(serializers.ModelSerializer):
    performed_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = LeadActivity
        fields = [
            "id",
            "lead",
            "activity_type",
            "description",
            "performed_by",
            "created_at",
        ]
        read_only_fields = ["id", "lead", "performed_by", "created_at"]


class LeadActivityCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeadActivity
        fields = ["activity_type", "description"]

    def validate_description(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Description cannot be empty.")
        return cleaned
