"""Safe provider registry introspection endpoints (never exposes secret values)."""

from fastapi import APIRouter

from app.adapters.registry import provider_registry

router = APIRouter(prefix="/providers", tags=["Providers"])


@router.get("/", summary="List registered telephony provider adapters")
async def list_providers() -> dict:
    return {
        "providers": provider_registry.list_status(),
    }
