"""Telephony webhook endpoint placeholders (no provider integration in Stage 01)."""

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post(
    "/{provider}",
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
    summary="Telephony provider webhook receiver (scaffold)",
)
async def receive_provider_webhook(provider: str) -> None:
    """Placeholder for future verified telephony webhook ingestion."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=(
            f"Webhook adapter for provider '{provider}' is not implemented in Stage 01."
        ),
    )
