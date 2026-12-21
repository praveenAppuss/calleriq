"""DRF serializers for LeadActivity timeline entries."""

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
        read_only_fields = ["id", "created_at"]
