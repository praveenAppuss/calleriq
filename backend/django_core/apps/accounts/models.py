"""Custom User model for CallerIQ with UUID primary key, unique email, and CRM roles."""

import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.common.services import normalize_phone_number

from .managers import UserManager


class UserRole(models.TextChoices):
    ADMIN = "ADMIN", "Admin"
    MANAGER = "MANAGER", "Manager"
    SALES_REP = "SALES_REP", "Sales Representative"


class User(AbstractUser):
    """Custom CRM user model supporting email-based authentication and roles."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    phone_number = models.CharField(
        max_length=32,
        blank=True,
        default="",
        help_text="International phone number (E.164 preferred, e.g. +14155550101).",
    )
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.SALES_REP,
        db_index=True,
    )
    is_available = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Server-side availability flag for smart incoming call routing.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        db_table = "accounts_user"
        ordering = ["-created_at"]
        verbose_name = "User"
        verbose_name_plural = "Users"
        indexes = [
            models.Index(fields=["role", "is_active"], name="idx_user_role_active"),
        ]

    def clean(self) -> None:
        super().clean()
        if self.email:
            self.email = self.email.strip().lower()
        if self.phone_number:
            self.phone_number = normalize_phone_number(self.phone_number)

    def save(self, *args, **kwargs) -> None:
        if self.email:
            self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    @property
    def full_name(self) -> str:
        return self.get_full_name().strip() or self.email

    def __str__(self) -> str:
        return f"{self.full_name} ({self.role})"
