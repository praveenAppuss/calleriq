"""Provider-neutral mock telephony adapter for local development and E2E testing."""

from collections.abc import Mapping
from typing import Any
from uuid import uuid4

from app.adapters.base import ProviderMetadata, TelephonyProviderAdapter
from app.schemas.events import CallDirection, CallEventType, NormalizedCallEvent


class MockTelephonyAdapter(TelephonyProviderAdapter):
    """Translates simulated mock telephony webhooks into NormalizedCallEvent."""

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            name="mock",
            display_name="Mock Simulator",
            is_implemented=True,
            webhook_path="/api/v1/webhooks/mock/incoming/",
            required_env_vars=(),
            notes="Active local development simulator — no external provider required.",
        )

    def verify_signature(
        self,
        headers: Mapping[str, str],
        raw_body: bytes,
    ) -> bool:
        # Mock adapter is only mounted when GATEWAY_ENABLE_MOCK_EVENTS=true
        # and GATEWAY_ENV != "production".
        return True

    def normalize_event(self, payload: Mapping[str, Any]) -> NormalizedCallEvent:
        direction = CallDirection(payload.get("direction", CallDirection.INBOUND.value))
        event_type = CallEventType(
            payload.get(
                "event_type",
                CallEventType.INCOMING_CALL.value
                if direction == CallDirection.INBOUND
                else CallEventType.OUTGOING_CALL.value,
            )
        )
        external_phone = str(payload["phone_number"])
        rep_phone = str(payload.get("representative_number") or "+14155550100")

        from_number = external_phone if direction == CallDirection.INBOUND else rep_phone
        to_number = rep_phone if direction == CallDirection.INBOUND else external_phone

        return NormalizedCallEvent(
            provider_event_id=payload.get("provider_event_id") or f"mock-evt-{uuid4().hex[:12]}",
            event_type=event_type,
            provider=self.provider_name,
            provider_call_id=str(payload["call_id"]),
            direction=direction,
            from_number=from_number,
            to_number=to_number,
            representative_email=payload.get("representative_email"),
            occurred_at=payload.get("occurred_at"),
            duration_seconds=payload.get("duration_seconds"),
            metadata=dict(payload.get("metadata") or {}),
        )
