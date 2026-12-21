"""DRF serializers for Pipeline records."""

from rest_framework import serializers

from .models import Pipeline


class PipelineSerializer(serializers.ModelSerializer):
    lead_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Pipeline
        fields = [
            "id",
            "name",
            "description",
            "source_type",
            "is_active",
            "lead_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "lead_count", "created_at", "updated_at"]
