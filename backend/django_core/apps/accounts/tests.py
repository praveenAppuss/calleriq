from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from apps.accounts.models import User, UserRole
from apps.common.services import normalize_phone_number


class CustomUserModelTests(TestCase):
    def test_create_user_uses_uuid_and_lowercases_email(self) -> None:
        user = User.objects.create_user(
            email="Sales.Rep@Example.COM",
            password="StrongPassword!123",
            first_name="Asha",
            last_name="Nair",
            role=UserRole.SALES_REP,
        )
        self.assertEqual(user.email, "sales.rep@example.com")
        self.assertEqual(user.role, UserRole.SALES_REP)
        self.assertTrue(user.check_password("StrongPassword!123"))
        self.assertFalse(user.is_staff)
        self.assertEqual(len(str(user.id)), 36)

    def test_create_superuser_sets_admin_role(self) -> None:
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password="AdminPassword!123",
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertEqual(admin.role, UserRole.ADMIN)

    def test_unique_email_constraint(self) -> None:
        User.objects.create_user(email="unique@example.com", password="Password!123", username="u1")
        with self.assertRaises(IntegrityError):
            User.objects.create_user(email="unique@example.com", password="Password!123", username="u2")

    def test_phone_normalization_supports_international_formats(self) -> None:
        self.assertEqual(normalize_phone_number("+1 (415) 555-0199"), "+14155550199")
        self.assertEqual(normalize_phone_number("+91 98765 43210"), "+919876543210")
        self.assertEqual(normalize_phone_number("+44 20 7946 0958"), "+442079460958")
        with self.assertRaises(ValidationError):
            normalize_phone_number("not-a-phone-number")
