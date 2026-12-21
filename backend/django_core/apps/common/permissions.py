"""Shared DRF permissions for internal service communication."""

import hmac

from django.conf import settings
from rest_framework.permissions import BasePermission

INTERNAL_TOKEN_HEADER = "HTTP_X_INTERNAL_SERVICE_TOKEN"


class HasInternalServiceToken(BasePermission):
    """Validates requests originating from the FastAPI call gateway.

    Uses constant-time comparison to avoid timing side-channel leaks.
    """

    message = "Invalid or missing internal service token."

    def has_permission(self, request, view) -> bool:
        expected = getattr(settings, "INTERNAL_SERVICE_TOKEN", "")
        provided = request.META.get(INTERNAL_TOKEN_HEADER, "")
        if not expected or not provided:
            return False
        return hmac.compare_digest(expected, provided)
