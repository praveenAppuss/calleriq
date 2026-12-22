"""Provider adapter placeholders for future real telephony integrations.

None of these adapters are active or claim to be integrated in Stage 06.
They establish clean extension points without inventing credentials,
account details, or unverified webhook signatures.
"""

from collections.abc import Mapping
from typing import Any

from app.adapters.base import ProviderMetadata, TelephonyProviderAdapter
from app.schemas.events import NormalizedCallEvent


class _UnimplementedProviderAdapter(TelephonyProviderAdapter):
    _display_name: str = ""
    _env_vars: tuple[str, ...] = ()
    _notes: str = ""

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            name=self.provider_name,
            display_name=self._display_name,
            is_implemented=False,
            webhook_path=f"/api/v1/webhooks/{self.provider_name}",
            required_env_vars=self._env_vars,
            notes=self._notes,
        )

    def verify_signature(self, headers: Mapping[str, str], raw_body: bytes) -> bool:
        raise NotImplementedError(
            f"Signature verification for '{self.provider_name}' is not implemented yet."
        )

    def normalize_event(self, payload: Mapping[str, Any]) -> NormalizedCallEvent:
        raise NotImplementedError(
            f"Event normalization for '{self.provider_name}' is not implemented yet."
        )


class TwilioPlaceholderAdapter(_UnimplementedProviderAdapter):
    provider_name = "twilio"
    _display_name = "Twilio"
    _env_vars = ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WEBHOOK_URL")
    _notes = "Extension point only — real Twilio integration not implemented."


class ExotelPlaceholderAdapter(_UnimplementedProviderAdapter):
    provider_name = "exotel"
    _display_name = "Exotel"
    _env_vars = ("EXOTEL_ACCOUNT_SID", "EXOTEL_API_KEY", "EXOTEL_API_TOKEN")
    _notes = "Extension point only — real Exotel integration not implemented."


class PlivoPlaceholderAdapter(_UnimplementedProviderAdapter):
    provider_name = "plivo"
    _display_name = "Plivo"
    _env_vars = ("PLIVO_AUTH_ID", "PLIVO_AUTH_TOKEN")
    _notes = "Extension point only — real Plivo integration not implemented."


class VonagePlaceholderAdapter(_UnimplementedProviderAdapter):
    provider_name = "vonage"
    _display_name = "Vonage"
    _env_vars = ("VONAGE_API_KEY", "VONAGE_API_SECRET", "VONAGE_SIGNATURE_SECRET")
    _notes = "Extension point only — real Vonage integration not implemented."
