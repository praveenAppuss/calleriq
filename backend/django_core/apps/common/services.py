"""Reusable phone number validation and E.164 normalization utilities.

Uses Google's `phonenumbers` library to support international formats
without assuming any single country.
"""

from __future__ import annotations

import phonenumbers
from django.core.exceptions import ValidationError


def normalize_phone_number(raw_number: str, default_region: str | None = None) -> str:
    """Validate and normalize a phone number into E.164 format (e.g. +14155550199).

    Raises Django ValidationError if the number cannot be parsed or is invalid.
    """
    if not raw_number or not str(raw_number).strip():
        raise ValidationError("Phone number is required.")

    candidate = str(raw_number).strip()
    region = default_region.upper() if default_region else None

    try:
        parsed = phonenumbers.parse(candidate, region)
    except phonenumbers.NumberParseException as exc:
        raise ValidationError(
            "Enter a valid international phone number including country code "
            "(e.g., +14155550199 or +919876543210)."
        ) from exc

    if not phonenumbers.is_possible_number(parsed) or not phonenumbers.is_valid_number(parsed):
        raise ValidationError(
            "Phone number is not valid. Please include a valid country code."
        )

    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
