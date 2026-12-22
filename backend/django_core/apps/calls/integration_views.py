"""Admin-only API serializers and views for telephony integration readiness."""

import os

from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin

from .models import IntegrationMode, TelephonyIntegrationConfig, TelephonyProviderChoice

DEFAULT_INTEGRATIONS = [
    {
        "provider": TelephonyProviderChoice.MOCK,
        "display_name": "Mock Simulator",
        "mode": IntegrationMode.MOCK,
        "is_enabled": True,
        "is_implemented": True,
        "webhook_url_path": "/api/v1/webhooks/mock/incoming/",
        "required_env_vars": [],
        "notes": "Development simulator — sends events through FastAPI -> Django -> PostgreSQL -> Redis.",
    },
    {
        "provider": TelephonyProviderChoice.TWILIO,
        "display_name": "Twilio",
        "mode": IntegrationMode.CLOUD_TELEPHONY,
        "is_enabled": False,
        "is_implemented": False,
        "webhook_url_path": "/api/v1/webhooks/twilio",
        "required_env_vars": ["TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WEBHOOK_URL"],
        "notes": "Placeholder extension point only — adapter not yet implemented.",
    },
    {
        "provider": TelephonyProviderChoice.EXOTEL,
        "display_name": "Exotel",
        "mode": IntegrationMode.CLOUD_TELEPHONY,
        "is_enabled": False,
        "is_implemented": False,
        "webhook_url_path": "/api/v1/webhooks/exotel",
        "required_env_vars": ["EXOTEL_ACCOUNT_SID", "EXOTEL_API_KEY", "EXOTEL_API_TOKEN"],
        "notes": "Placeholder extension point only — adapter not yet implemented.",
    },
    {
        "provider": TelephonyProviderChoice.PLIVO,
        "display_name": "Plivo",
        "mode": IntegrationMode.CLOUD_TELEPHONY,
        "is_enabled": False,
        "is_implemented": False,
        "webhook_url_path": "/api/v1/webhooks/plivo",
        "required_env_vars": ["PLIVO_AUTH_ID", "PLIVO_AUTH_TOKEN"],
        "notes": "Placeholder extension point only — adapter not yet implemented.",
    },
    {
        "provider": TelephonyProviderChoice.VONAGE,
        "display_name": "Vonage",
        "mode": IntegrationMode.CLOUD_TELEPHONY,
        "is_enabled": False,
        "is_implemented": False,
        "webhook_url_path": "/api/v1/webhooks/vonage",
        "required_env_vars": ["VONAGE_API_KEY", "VONAGE_API_SECRET", "VONAGE_SIGNATURE_SECRET"],
        "notes": "Placeholder extension point only — adapter not yet implemented.",
    },
]


def ensure_default_integrations() -> None:
    for item in DEFAULT_INTEGRATIONS:
        TelephonyIntegrationConfig.objects.get_or_create(
            provider=item["provider"],
            defaults=item,
        )


class TelephonyIntegrationSerializer(serializers.ModelSerializer):
    missing_env_vars = serializers.SerializerMethodField()
    credentials_configured = serializers.SerializerMethodField()
    status_label = serializers.SerializerMethodField()

    class Meta:
        model = TelephonyIntegrationConfig
        fields = [
            "id",
            "provider",
            "display_name",
            "mode",
            "is_enabled",
            "is_implemented",
            "webhook_url_path",
            "required_env_vars",
            "missing_env_vars",
            "credentials_configured",
            "status_label",
            "notes",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "provider",
            "display_name",
            "is_implemented",
            "webhook_url_path",
            "required_env_vars",
            "missing_env_vars",
            "credentials_configured",
            "status_label",
            "updated_at",
        ]

    def get_missing_env_vars(self, obj: TelephonyIntegrationConfig) -> list[str]:
        return [
            var for var in (obj.required_env_vars or [])
            if not os.getenv(var, "").strip()
        ]

    def get_credentials_configured(self, obj: TelephonyIntegrationConfig) -> bool:
        if obj.provider == TelephonyProviderChoice.MOCK:
            return True
        req = obj.required_env_vars or []
        return bool(req) and len(self.get_missing_env_vars(obj)) == 0

    def get_status_label(self, obj: TelephonyIntegrationConfig) -> str:
        if obj.provider == TelephonyProviderChoice.MOCK:
            return "MOCK_ACTIVE" if obj.is_enabled else "DISABLED"
        if not obj.is_implemented:
            return "NOT_IMPLEMENTED"
        if not self.get_credentials_configured(obj):
            return "MISSING_CREDENTIALS"
        return "READY_DISABLED" if not obj.is_enabled else "CONFIGURED"


class TelephonyIntegrationUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelephonyIntegrationConfig
        fields = ["is_enabled", "mode", "notes"]

    def validate(self, attrs):
        instance = self.instance
        if (
            instance
            and not instance.is_implemented
            and attrs.get("is_enabled") is True
        ):
            raise serializers.ValidationError(
                {
                    "is_enabled": (
                        f"{instance.display_name} adapter is not implemented yet "
                        "and cannot be enabled."
                    )
                }
            )
        return attrs


class TelephonyIntegrationListView(APIView):
    """GET: Admin-only view of telephony integration modes & credential readiness."""

    permission_classes = [IsAdmin]

    @extend_schema(
        summary="List telephony integration configurations (Admin only)",
        tags=["Telephony Integrations"],
        responses={200: TelephonyIntegrationSerializer(many=True)},
    )
    def get(self, request):
        ensure_default_integrations()
        configs = TelephonyIntegrationConfig.objects.all()
        return Response(
            {
                "integrations": TelephonyIntegrationSerializer(configs, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class TelephonyIntegrationUpdateView(APIView):
    """PATCH: Admin-only update for integration enabled state, mode, or notes."""

    permission_classes = [IsAdmin]

    @extend_schema(
        summary="Update telephony integration config (Admin only)",
        tags=["Telephony Integrations"],
        request=TelephonyIntegrationUpdateSerializer,
        responses={200: TelephonyIntegrationSerializer},
    )
    def patch(self, request, provider: str):
        ensure_default_integrations()
        key = provider.strip().upper()
        config = TelephonyIntegrationConfig.objects.filter(provider=key).first()
        if config is None:
            return Response(
                {
                    "error": {
                        "status_code": 404,
                        "message": f"Unknown telephony provider '{provider}'.",
                        "details": {},
                    }
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TelephonyIntegrationUpdateSerializer(
            config, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(config, field, value)
        config.updated_by = request.user
        config.save()
        return Response(
            TelephonyIntegrationSerializer(config).data,
            status=status.HTTP_200_OK,
        )
