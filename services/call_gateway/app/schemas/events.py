"""Normalized, provider-independent call event schemas."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator

E164_PATTERN = re.compile(r"^\+?[1-9]\d{6,14}$")


class CallEventType(str, Enum):
    """Canonical lifecycle events forwarded to Django Core."""

    INCOMING_CALL = "incoming_call"
    OUTGOING_CALL = "outgoing_call"
    CALL_ANSWERED = "call_answered"
    CALL_COMPLETED = "call_completed"
    CALL_FAILED = "call_failed"


class CallDirection(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class NormalizedCallEvent(BaseModel):
    """Provider-agnostic call event payload sent to Django Core."""

    event_id: UUID = Field(default_factory=uuid4)
    event_type: CallEventType
    provider: str = Field(min_length=2, max_length=64)
    provider_call_id: str = Field(min_length=1, max_length=128)
    direction: CallDirection
    from_number: str = Field(description="Caller phone number in E.164 format")
    to_number: str = Field(description="Recipient phone number in E.164 format")
    occurred_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    duration_seconds: int | None = Field(default=None, ge=0)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("from_number", "to_number")
    @classmethod
    def validate_phone_number(cls, value: str) -> str:
        cleaned = value.strip()
        if not E164_PATTERN.match(cleaned):
            raise ValueError(
                "Phone number must contain 7-15 digits and optional leading '+'."
            )
        return cleaned

    @field_validator("provider")
    @classmethod
    def normalize_provider_name(cls, value: str) -> str:
        return value.strip().lower()


class HealthResponse(BaseModel):
    """Health check response schema."""

    service: str = "calleriq-call-gateway"
    status: str = "ok"
    environment: str
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
