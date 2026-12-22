"""Safe provider registry introspection endpoints (never exposes secret values)."""

import hmac

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.adapters.registry import provider_registry
from app.core.config import Settings, get_settings

router = APIRouter(prefix="/providers", tags=["Providers"])


@router.get("/", summary="List registered telephony provider adapters")
async def list_providers(
    settings: Settings = Depends(get_settings),
    x_internal_service_token: str | None = Header(default=None),
) -> dict:
    # In production, require the internal service token before exposing env var names.
    if settings.is_production:
        expected = settings.internal_service_token
        provided = x_internal_service_token or ""
        if not expected or not provided or not hmac.compare_digest(expected, provided):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Internal service authentication required in production.",
            )

    return {
        "providers": provider_registry.list_status(),
    }
