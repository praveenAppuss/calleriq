"""CallLog model preserving historical call events, including unknown callers."""

import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.services import normalize_phone_number


class CallDirection(models.TextChoices):
    INBOUND = "INBOUND", "Inbound"
    OUTBOUND = "OUTBOUND", "Outbound"


class CallStatus(models.TextChoices):
    RINGING = "RINGING", "Ringing"
    ANSWERED = "ANSWERED", "Answered"
    COMPLETED = "COMPLETED", "Completed"
    REJECTED = "REJECTED", "Rejected"
    MISSED = "MISSED", "Missed"
    FAILED = "FAILED", "Failed"
    BUSY = "BUSY", "Busy"
    CANCELLED = "CANCELLED", "Cancelled"


class CallLog(models.Model):
    """Historically accurate call log owned exclusively by Django Core.

    Supports unknown callers (lead=None) and unassigned calls (representative=None).
    Uses SET_NULL on lead/representative to prevent cascading deletion of call history.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lead = models.ForeignKey(
        "leads.Lead",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="call_logs",
        db_index=True,
    )
    phone_number = models.CharField(
        max_length=32,
        help_text="Phone number reported by the telephony event or rep.",
    )
    normalized_phone_number = models.CharField(
        max_length=20,
        db_index=True,
        editable=False,
        help_text="Canonical E.164 phone number for caller matching.",
    )
    representative = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="handled_calls",
        db_index=True,
    )
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="claimed_calls",
        help_text="Actual representative who accepted/handled the call.",
    )
    routing_stage = models.CharField(
        max_length=20,
        default="PRIMARY",
        db_index=True,
        help_text="Routing state: PRIMARY, FALLBACK, CLAIMED, or UNANSWERED.",
    )
    offered_to_ids = models.JSONField(
        default=list,
        blank=True,
        help_text="List of representative UUID strings offered this call.",
    )
    routing_timeout_seconds = models.PositiveIntegerField(
        default=15,
        help_text="Configured timeout before escalating to fallback representatives.",
    )
    escalation_due_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Server-side deadline for automatic escalation or missed-call transition.",
    )
    direction = models.CharField(
        max_length=16,
        choices=CallDirection.choices,
        db_index=True,
    )
    status = models.CharField(
        max_length=16,
        choices=CallStatus.choices,
        default=CallStatus.RINGING,
        db_index=True,
    )
    provider = models.CharField(max_length=64, db_index=True)
    provider_call_id = models.CharField(max_length=128)
    started_at = models.DateTimeField(db_index=True)
    answered_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.PositiveIntegerField(null=True, blank=True)
    is_demo = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Explicit marker for seeded demo/test call logs excluded from operational views.",
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "calls_call_log"
        ordering = ["-started_at"]
        verbose_name = "Call Log"
        verbose_name_plural = "Call Logs"
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_call_id"],
                name="uq_call_provider_event_id",
            ),
            models.CheckConstraint(
                condition=models.Q(duration_seconds__isnull=True)
                | models.Q(duration_seconds__gte=0),
                name="chk_call_duration_non_negative",
            ),
        ]
        indexes = [
            models.Index(
                fields=["normalized_phone_number", "-started_at"],
                name="idx_call_phone_started",
            ),
            models.Index(
                fields=["representative", "-started_at"],
                name="idx_call_rep_started",
            ),
            models.Index(
                fields=["lead", "-started_at"],
                name="idx_call_lead_started",
            ),
            models.Index(
                fields=["status", "direction"],
                name="idx_call_status_direction",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.provider:
            self.provider = self.provider.strip().lower()
        self.normalized_phone_number = normalize_phone_number(self.phone_number)
        if self.answered_at and self.started_at and self.answered_at < self.started_at:
            raise ValidationError({"answered_at": "answered_at cannot be before started_at."})
        if self.ended_at and self.started_at and self.ended_at < self.started_at:
            raise ValidationError({"ended_at": "ended_at cannot be before started_at."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        target = self.lead.full_name if self.lead else "Unknown Caller"
        return f"{self.direction} {self.status} — {target} ({self.normalized_phone_number})"


class CallEvent(models.Model):
    """Idempotent log of raw normalized provider events for replay/deduplication safety."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    call_log = models.ForeignKey(
        CallLog,
        on_delete=models.CASCADE,
        related_name="events",
    )
    provider = models.CharField(max_length=64, db_index=True)
    provider_event_id = models.CharField(max_length=128)
    event_type = models.CharField(max_length=32, db_index=True)
    occurred_at = models.DateTimeField(db_index=True)
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "calls_call_event"
        ordering = ["-occurred_at"]
        verbose_name = "Call Event"
        verbose_name_plural = "Call Events"
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_event_id"],
                name="uq_call_event_provider_event_id",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.provider}:{self.provider_event_id} ({self.event_type})"


class TelephonyProviderChoice(models.TextChoices):
    MOCK = "MOCK", "Mock Simulator"
    TWILIO = "TWILIO", "Twilio (Future)"
    EXOTEL = "EXOTEL", "Exotel (Future)"
    PLIVO = "PLIVO", "Plivo (Future)"
    VONAGE = "VONAGE", "Vonage (Future)"


class IntegrationMode(models.TextChoices):
    MOCK = "MOCK", "Mock Development Mode"
    CLOUD_TELEPHONY = "CLOUD_TELEPHONY", "Cloud Telephony Webhook"
    PBX = "PBX", "Company PBX Webhook"
    ANDROID_COMPANION = "ANDROID_COMPANION", "Android Companion App (Future)"


class TelephonyIntegrationConfig(models.Model):
    """Stores non-secret telephony integration state & readiness metadata.

    API tokens and signing secrets live ONLY in backend environment variables
    and are never stored in this table or returned to the frontend.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.CharField(
        max_length=32,
        choices=TelephonyProviderChoice.choices,
        unique=True,
        db_index=True,
    )
    display_name = models.CharField(max_length=64)
    mode = models.CharField(
        max_length=32,
        choices=IntegrationMode.choices,
        default=IntegrationMode.MOCK,
    )
    is_enabled = models.BooleanField(default=False)
    is_implemented = models.BooleanField(default=False)
    webhook_url_path = models.CharField(max_length=160)
    required_env_vars = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True, default="")
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_integrations",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "calls_telephony_integration_config"
        ordering = ["-is_implemented", "provider"]
        verbose_name = "Telephony Integration Config"
        verbose_name_plural = "Telephony Integration Configs"

    def __str__(self) -> str:
        state = "Enabled" if self.is_enabled else "Disabled"
        return f"{self.display_name} ({state})"
