"""Sales and lead acquisition Pipeline model."""

import uuid

from django.db import models


class PipelineSourceType(models.TextChoices):
    WEBINAR = "WEBINAR", "Webinar"
    SEMINAR = "SEMINAR", "Seminar"
    META_ADS = "META_ADS", "Meta Ads"
    COLLEGE_DATA = "COLLEGE_DATA", "College Data"
    REFERRAL = "REFERRAL", "Referral"
    WEBSITE = "WEBSITE", "Website"
    OTHER = "OTHER", "Other"


class Pipeline(models.Model):
    """Represents a lead acquisition channel or sales pipeline."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True, default="")
    source_type = models.CharField(
        max_length=32,
        choices=PipelineSourceType.choices,
        default=PipelineSourceType.OTHER,
        db_index=True,
    )
    is_active = models.BooleanField(default=True, db_index=True)
    is_demo = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Explicit marker for seeded demo/test pipelines excluded from operational views.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pipelines_pipeline"
        ordering = ["name"]
        verbose_name = "Pipeline"
        verbose_name_plural = "Pipelines"
        indexes = [
            models.Index(
                fields=["source_type", "is_active"],
                name="idx_pipeline_source_active",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.source_type})"
