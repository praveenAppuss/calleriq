"""Provider-agnostic telephony adapter contract."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any

from app.schemas.events import NormalizedCallEvent


class TelephonyProviderAdapter(ABC):
    """Base interface implemented by concrete telephony provider adapters.

    Concrete integrations (e.g., Twilio, Exotel, Plivo, Vonage) will be
    implemented in later stages without altering downstream Django logic.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique lowercase identifier for the telephony provider."""

    @abstractmethod
    def verify_signature(
        self,
        headers: Mapping[str, str],
        raw_body: bytes,
    ) -> bool:
        """Verify the cryptographic authenticity of an incoming webhook."""

    @abstractmethod
    def normalize_event(
        self,
        payload: Mapping[str, Any],
    ) -> NormalizedCallEvent:
        """Convert a provider-specific webhook payload into NormalizedCallEvent."""
