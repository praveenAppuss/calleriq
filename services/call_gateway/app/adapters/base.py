"""Provider-agnostic telephony adapter contract and metadata."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from app.schemas.events import NormalizedCallEvent


@dataclass(frozen=True)
class ProviderMetadata:
    """Declarative capability metadata exposed safely to admins."""

    name: str
    display_name: str
    is_implemented: bool
    webhook_path: str
    required_env_vars: tuple[str, ...] = field(default_factory=tuple)
    notes: str = ""


class TelephonyProviderAdapter(ABC):
    """Base interface implemented by concrete telephony provider adapters.

    Every adapter translates provider-specific webhooks into the single
    canonical `NormalizedCallEvent` schema so Django CRM remains completely
    decoupled from telephony vendors.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique lowercase identifier for the telephony provider."""

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            name=self.provider_name,
            display_name=self.provider_name.title(),
            is_implemented=False,
            webhook_path=f"/api/v1/webhooks/{self.provider_name}",
        )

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
