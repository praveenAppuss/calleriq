"""LeadActivity model capturing the chronological history of each lead."""

import uuid

from django.conf import settings
from django.db import models


class ActivityType(models.TextChoices):
    NOTE = "NOTE", "Note"
    STATUS_CHANGE = "STATUS_CHANGE", "Status Change"
    PIPELINE_UPDATE = "PIPELINE_UPDATE", "Pipeline Update"
    ASSIGNMENT = "ASSIGNMENT", "Assignment"
    CALL = "CALL", "Call"
    OTHER = "OTHER", "Other"


class LeadActivity(models.Model):
    """Immutable audit timeline entry for a lead."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lead = models.ForeignKey(
        "leads.Lead",
        on_delete=models.CASCADE,
        related_name="activities",
        db_index=True,
    )
    activity_type = models.CharField(
        max_length=24,
        choices=ActivityType.choices,
        default=ActivityType.NOTE,
        db_index=True,
    )
    description = models.TextField()
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_activities",
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "activities_lead_activity"
        ordering = ["-created_at"]
        verbose_name = "Lead Activity"
        verbose_name_plural = "Lead Activities"
        indexes = [
            models.Index(
                fields=["lead", "-created_at"],
                name="idx_activity_lead_created",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.activity_type} — {self.lead_id}"
