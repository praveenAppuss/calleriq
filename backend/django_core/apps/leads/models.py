"""Lead model with international E.164 phone normalization and duplicate protection."""

import uuid

from django.conf import settings
from django.db import models

from apps.common.services import normalize_phone_number


class LeadStatus(models.TextChoices):
    NEW = "NEW", "New"
    CONTACTED = "CONTACTED", "Contacted"
    QUALIFIED = "QUALIFIED", "Qualified"
    CONVERTED = "CONVERTED", "Converted"
    LOST = "LOST", "Lost"


class Lead(models.Model):
    """CRM lead record indexed for real-time caller ID lookup."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=160, db_index=True)
    phone_number = models.CharField(
        max_length=32,
        help_text="Original phone number as provided (international format supported).",
    )
    normalized_phone_number = models.CharField(
        max_length=20,
        db_index=True,
        editable=False,
        help_text="Canonical E.164 format used for duplicate prevention and Caller ID matching.",
    )
    email = models.EmailField(blank=True, default="", db_index=True)
    location = models.CharField(max_length=160, blank=True, default="")
    father_name = models.CharField(max_length=160, blank=True, default="")
    mother_name = models.CharField(max_length=160, blank=True, default="")
    pipeline = models.ForeignKey(
        "pipelines.Pipeline",
        on_delete=models.PROTECT,
        related_name="leads",
        db_index=True,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_leads",
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=LeadStatus.choices,
        default=LeadStatus.NEW,
        db_index=True,
    )
    notes = models.TextField(blank=True, default="")
    is_archived = models.BooleanField(default=False, db_index=True)
    is_demo = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Explicit marker for seeded demo/test leads excluded from operational views.",
    )
    archived_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "leads_lead"
        ordering = ["-created_at"]
        verbose_name = "Lead"
        verbose_name_plural = "Leads"
        constraints = [
            models.UniqueConstraint(
                fields=["normalized_phone_number"],
                name="uq_lead_normalized_phone",
            ),
        ]
        indexes = [
            models.Index(
                fields=["pipeline", "status"],
                name="idx_lead_pipeline_status",
            ),
            models.Index(
                fields=["assigned_to", "status"],
                name="idx_lead_assignee_status",
            ),
            models.Index(
                fields=["is_archived", "normalized_phone_number"],
                name="idx_lead_active_phone",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.email:
            self.email = self.email.strip().lower()
        self.normalized_phone_number = normalize_phone_number(self.phone_number)

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.full_name} ({self.normalized_phone_number})"
