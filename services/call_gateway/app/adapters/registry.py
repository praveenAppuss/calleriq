"""Central registry / factory for CallerIQ telephony provider adapters."""

import os

from app.adapters.base import TelephonyProviderAdapter
from app.adapters.mock import MockTelephonyAdapter
from app.adapters.placeholders import (
    ExotelPlaceholderAdapter,
    PlivoPlaceholderAdapter,
    TwilioPlaceholderAdapter,
    VonagePlaceholderAdapter,
)


class UnknownProviderError(KeyError):
    """Raised when requesting a telephony provider not registered in the gateway."""


class ProviderRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, TelephonyProviderAdapter] = {}

    def register(self, adapter: TelephonyProviderAdapter) -> None:
        self._adapters[adapter.provider_name.strip().lower()] = adapter

    def get(self, provider_name: str) -> TelephonyProviderAdapter:
        key = provider_name.strip().lower()
        if key not in self._adapters:
            raise UnknownProviderError(f"Unknown telephony provider: '{provider_name}'.")
        return self._adapters[key]

    def list_status(self) -> list[dict]:
        """Return safe provider metadata & credential presence flags (never secret values)."""
        items = []
        for adapter in self._adapters.values():
            meta = adapter.metadata
            env_status = {
                var: bool(os.getenv(var, "").strip())
                for var in meta.required_env_vars
            }
            missing = [var for var, present in env_status.items() if not present]
            items.append(
                {
                    "name": meta.name,
                    "display_name": meta.display_name,
                    "is_implemented": meta.is_implemented,
                    "webhook_path": meta.webhook_path,
                    "required_env_vars": list(meta.required_env_vars),
                    "missing_env_vars": missing,
                    "credentials_configured": len(missing) == 0 and len(meta.required_env_vars) > 0,
                    "notes": meta.notes,
                }
            )
        return items


def build_default_registry() -> ProviderRegistry:
    registry = ProviderRegistry()
    registry.register(MockTelephonyAdapter())
    registry.register(TwilioPlaceholderAdapter())
    registry.register(ExotelPlaceholderAdapter())
    registry.register(PlivoPlaceholderAdapter())
    registry.register(VonagePlaceholderAdapter())
    return registry


provider_registry = build_default_registry()
