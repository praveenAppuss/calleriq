"""Safe, read-only user serializers for nested CRM API responses."""

from rest_framework import serializers

from .models import User


class UserSummarySerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = ["id", "full_name", "email", "role", "is_active"]
        read_only_fields = fields
