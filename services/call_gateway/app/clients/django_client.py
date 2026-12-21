"""Secure HTTP client interface for forwarding normalized events to Django Core."""

from abc import ABC, abstractmethod
import logging

import httpx

from app.core.config import Settings
from app.schemas.events import NormalizedCallEvent

logger = logging.getLogger(__name__)

INTERNAL_TOKEN_HEADER = "X-Internal-Service-Token"
INTERNAL_EVENTS_PATH = "/api/v1/calls/internal/events/"


class DjangoEventClient(ABC):
    """Abstract forwarding interface so tests can substitute fake clients."""

    @abstractmethod
    async def forward_event(self, event: NormalizedCallEvent) -> dict:
        """Send a normalized call event to Django Core."""


class HttpDjangoEventClient(DjangoEventClient):
    """Production-ready HTTP client authenticated with X-Internal-Service-Token."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.django_internal_base_url.rstrip("/")
        self._token = settings.internal_service_token
        self._timeout = settings.gateway_request_timeout_seconds

    async def forward_event(self, event: NormalizedCallEvent) -> dict:
        if not self._token:
            raise RuntimeError(
                "INTERNAL_SERVICE_TOKEN is required to forward events to Django."
            )

        url = f"{self._base_url}{INTERNAL_EVENTS_PATH}"
        headers = {
            INTERNAL_TOKEN_HEADER: self._token,
            "Content-Type": "application/json",
        }
        payload = event.model_dump(mode="json")

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            logger.info(
                "forwarded_event event_id=%s event_type=%s provider=%s",
                event.event_id,
                event.event_type.value,
                event.provider,
            )
            return response.json()
