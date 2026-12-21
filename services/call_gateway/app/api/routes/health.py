"""Health check route for CallerIQ Call Gateway."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.events import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(environment=settings.gateway_env)
