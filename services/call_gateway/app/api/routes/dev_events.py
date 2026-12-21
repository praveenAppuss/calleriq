"""Development-only mock event endpoint, excluded from production builds."""

from fastapi import APIRouter, status

from app.schemas.events import NormalizedCallEvent

router = APIRouter(prefix="/dev", tags=["Development"])


@router.post(
    "/events/validate",
    status_code=status.HTTP_200_OK,
    summary="Validate a normalized call event payload (development only)",
)
async def validate_mock_event(event: NormalizedCallEvent) -> dict:
    """Validates a NormalizedCallEvent without forwarding to Django or storing data."""
    return {
        "mode": "development-validation-only",
        "forwarded": False,
        "event": event.model_dump(mode="json"),
    }
