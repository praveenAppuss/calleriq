"""Documented mock webhook routes forwarding normalized events to Django Core."""

import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError

from app.adapters.mock import MockTelephonyAdapter
from app.clients.django_client import DjangoEventClient, HttpDjangoEventClient
from app.core.config import Settings, get_settings
from app.schemas.events import (
    CallDirection,
    CallEventType,
    MockCallWebhookPayload,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Mock Telephony Webhooks"])
adapter = MockTelephonyAdapter()


def get_django_client(settings: Settings = Depends(get_settings)) -> DjangoEventClient:
    return HttpDjangoEventClient(settings)


async def _process_and_forward(
    payload: MockCallWebhookPayload,
    django_client: DjangoEventClient,
    *,
    forced_direction: CallDirection | None = None,
    forced_event_type: CallEventType | None = None,
) -> dict:
    raw = payload.model_dump()
    if forced_direction is not None:
        raw["direction"] = forced_direction.value
    if forced_event_type is not None:
        raw["event_type"] = forced_event_type.value
    if raw.get("direction") is None:
        raw["direction"] = CallDirection.INBOUND.value
    if raw.get("event_type") is None:
        raw["event_type"] = (
            CallEventType.INCOMING_CALL.value
            if raw["direction"] == CallDirection.INBOUND.value
            else CallEventType.OUTGOING_CALL.value
        )

    try:
        normalized = adapter.normalize_event(raw)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid call event payload: {exc}",
        ) from exc

    try:
        django_result = await django_client.forward_event(normalized)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "django_forward_http_error status=%s call_id=%s",
            exc.response.status_code,
            normalized.provider_call_id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Django Core rejected call event (HTTP {exc.response.status_code}).",
        ) from exc
    except httpx.RequestError as exc:
        logger.error("django_forward_unreachable call_id=%s", normalized.provider_call_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to reach Django Core internal event endpoint.",
        ) from exc

    return {
        "accepted": True,
        "provider": normalized.provider,
        "provider_event_id": normalized.provider_event_id,
        "provider_call_id": normalized.provider_call_id,
        "event_type": normalized.event_type.value,
        "direction": normalized.direction.value,
        "django": django_result,
    }


@router.get("/calls/health/", summary="Call webhook subsystem health")
async def calls_health(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "service": "calleriq-call-gateway",
        "subsystem": "calls",
        "status": "ok",
        "mock_events_enabled": settings.gateway_enable_mock_events and not settings.is_production,
    }


@router.post(
    "/webhooks/mock/incoming/",
    status_code=status.HTTP_200_OK,
    summary="Receive simulated incoming call event",
)
async def mock_incoming_call(
    payload: MockCallWebhookPayload,
    django_client: DjangoEventClient = Depends(get_django_client),
) -> dict:
    return await _process_and_forward(
        payload,
        django_client,
        forced_direction=CallDirection.INBOUND,
        forced_event_type=payload.event_type or CallEventType.INCOMING_CALL,
    )


@router.post(
    "/webhooks/mock/outgoing/",
    status_code=status.HTTP_200_OK,
    summary="Receive simulated outgoing call event",
)
async def mock_outgoing_call(
    payload: MockCallWebhookPayload,
    django_client: DjangoEventClient = Depends(get_django_client),
) -> dict:
    return await _process_and_forward(
        payload,
        django_client,
        forced_direction=CallDirection.OUTBOUND,
        forced_event_type=payload.event_type or CallEventType.OUTGOING_CALL,
    )


@router.post(
    "/webhooks/mock/events/",
    status_code=status.HTTP_200_OK,
    summary="Receive simulated call lifecycle event",
)
async def mock_lifecycle_event(
    payload: MockCallWebhookPayload,
    django_client: DjangoEventClient = Depends(get_django_client),
) -> dict:
    return await _process_and_forward(payload, django_client)
