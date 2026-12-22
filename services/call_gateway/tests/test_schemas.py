import pytest
from pydantic import ValidationError

from app.schemas.events import CallDirection, CallEventType, NormalizedCallEvent


@pytest.mark.parametrize(
    "event_type",
    [
        CallEventType.INCOMING_CALL,
        CallEventType.OUTGOING_CALL,
        CallEventType.CALL_ANSWERED,
        CallEventType.CALL_COMPLETED,
        CallEventType.CALL_REJECTED,
        CallEventType.CALL_FAILED,
    ],
)
def test_normalized_call_event_accepts_all_lifecycle_types(
    event_type: CallEventType,
) -> None:
    event = NormalizedCallEvent(
        event_type=event_type,
        provider="  Twilio ",
        provider_call_id="CA1234567890",
        direction=CallDirection.INBOUND,
        from_number="+14155550101",
        to_number="+14155550199",
        duration_seconds=42 if event_type == CallEventType.CALL_COMPLETED else None,
    )
    assert event.provider == "twilio"
    assert event.event_type == event_type


def test_normalized_call_event_rejects_invalid_phone_number() -> None:
    with pytest.raises(ValidationError):
        NormalizedCallEvent(
            event_type=CallEventType.INCOMING_CALL,
            provider="exotel",
            provider_call_id="call-001",
            direction=CallDirection.INBOUND,
            from_number="not-a-number",
            to_number="+14155550199",
        )


def test_normalized_call_event_rejects_negative_duration() -> None:
    with pytest.raises(ValidationError):
        NormalizedCallEvent(
            event_type=CallEventType.CALL_COMPLETED,
            provider="plivo",
            provider_call_id="call-002",
            direction=CallDirection.OUTBOUND,
            from_number="+14155550101",
            to_number="+14155550199",
            duration_seconds=-5,
        )
