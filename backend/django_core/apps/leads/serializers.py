"""DRF serializers for Lead CRUD, assignment, and phone lookup endpoints."""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import User, UserRole
from apps.accounts.serializers import UserSummarySerializer
from apps.common.services import normalize_phone_number
from apps.pipelines.models import Pipeline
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
            "is_archived",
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
            "is_archived",
            "archived_at",
            "activity_count",
            "call_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class LeadWriteSerializer(serializers.ModelSerializer):
    pipeline = serializers.PrimaryKeyRelatedField(queryset=Pipeline.objects.filter(is_active=True))
    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True, role=UserRole.SALES_REP),
        allow_null=True,
        required=False,
    )

    class Meta:
        model = Lead
        fields = [
            "full_name",
            "phone_number",
            "email",
            "location",
            "father_name",
            "mother_name",
            "pipeline",
            "assigned_to",
            "status",
            "notes",
        ]

    def validate_phone_number(self, value: str) -> str:
        try:
            normalized = normalize_phone_number(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0]) from exc

        qs = Lead.objects.filter(normalized_phone_number=normalized)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A lead with this phone number already exists."
            )
        return value.strip()

    def validate_assigned_to(self, value):
        request = self.context.get("request")
        # SALES_REP cannot reassign leads to another representative.
        if (
            request
            and request.user.role == UserRole.SALES_REP
            and value is not None
            and value.id != request.user.id
        ):
            raise serializers.ValidationError(
                "Sales representatives cannot assign leads to other users."
            )
        return value


class LeadAssignSerializer(serializers.Serializer):
    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True, role=UserRole.SALES_REP),
        allow_null=True,
    )


class LeadLookupMatchSerializer(serializers.Serializer):
    matched = serializers.BooleanField()
    is_new_caller = serializers.BooleanField()
    normalized_phone_number = serializers.CharField()
    lead = LeadListSerializer(allow_null=True)
