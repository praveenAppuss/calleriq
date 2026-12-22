"""Normalized, provider-independent call event schemas."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

import phonenumbers
from pydantic import BaseModel, Field, field_validator

E164_FALLBACK_PATTERN = re.compile(r"^\+?[1-9]\d{6,14}$")


def normalize_e164(raw_number: str) -> str:
    """Normalize an international phone number to canonical E.164 format."""
    cleaned = raw_number.strip()
    if not cleaned:
        raise ValueError("Phone number cannot be empty.")
    try:
        parsed = phonenumbers.parse(cleaned, None)
        if phonenumbers.is_possible_number(parsed) and phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except phonenumbers.NumberParseException:
        pass
    compact = re.sub(r"[\s\-\(\)]", "", cleaned)
    if not E164_FALLBACK_PATTERN.match(compact):
        raise ValueError("Phone number must be a valid international number (e.g. +14155550199).")
    return compact if compact.startswith("+") else f"+{compact}"


class CallEventType(str, Enum):
    """Canonical lifecycle events forwarded to Django Core."""

    INCOMING_CALL = "incoming_call"
    OUTGOING_CALL = "outgoing_call"
    CALL_ANSWERED = "call_answered"
    CALL_COMPLETED = "call_completed"
    CALL_REJECTED = "call_rejected"
    CALL_FAILED = "call_failed"


class CallDirection(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class NormalizedCallEvent(BaseModel):
    """Provider-agnostic call event payload sent to Django Core."""

    event_id: UUID = Field(default_factory=uuid4)
    provider_event_id: str = Field(
        default_factory=lambda: str(uuid4()),
        min_length=1,
        max_length=128,
        description="Unique event identifier from the provider for idempotency.",
    )
    event_type: CallEventType
    provider: str = Field(min_length=2, max_length=64)
    provider_call_id: str = Field(min_length=1, max_length=128)
    direction: CallDirection
    from_number: str = Field(description="Caller phone number in E.164 format")
    to_number: str = Field(description="Recipient phone number in E.164 format")
    representative_email: str | None = Field(
        default=None,
        description="Optional sales representative email identifier.",
    )
    occurred_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    duration_seconds: int | None = Field(default=None, ge=0)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("from_number", "to_number")
    @classmethod
    def validate_phone_number(cls, value: str) -> str:
        return normalize_e164(value)

    @field_validator("provider")
    @classmethod
    def normalize_provider_name(cls, value: str) -> str:
        return value.strip().lower()


class MockCallWebhookPayload(BaseModel):
    """Input payload accepted by the provider-neutral mock webhook endpoints."""

    provider_event_id: str | None = Field(default=None, max_length=128)
    call_id: str = Field(min_length=1, max_length=128)
    phone_number: str = Field(description="External caller/recipient phone number")
    representative_number: str = Field(default="+14155550100")
    representative_email: str | None = None
    direction: CallDirection | None = None
    event_type: CallEventType | None = None
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_seconds: int | None = Field(default=None, ge=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    """Health check response schema."""

    service: str = "calleriq-call-gateway"
    status: str = "ok"
    environment: str
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
