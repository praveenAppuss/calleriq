"""Serializers for user management and sales representative listing APIs."""

from django.contrib.auth import password_validation
from rest_framework import serializers

from apps.common.services import normalize_phone_number

from .models import User, UserRole


class UserDetailSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "phone_number",
            "role",
            "is_active",
            "date_joined",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "date_joined", "created_at", "updated_at"]


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "phone_number",
            "role",
            "is_active",
            "password",
        ]
        read_only_fields = ["id"]

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return normalized

    def validate_phone_number(self, value: str) -> str:
        if not value:
            return ""
        return normalize_phone_number(value)

    def validate_password(self, value: str) -> str:
        password_validation.validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone_number", "role"]

    def validate_phone_number(self, value: str) -> str:
        if not value:
            return ""
        return normalize_phone_number(value)

    def validate_role(self, value: str) -> str:
        request = self.context.get("request")
        # Prevent self role escalation or downgrading oneself out of ADMIN accidentally.
        if request and self.instance and self.instance.id == request.user.id:
            if value != self.instance.role:
                raise serializers.ValidationError(
                    "You cannot change your own role."
                )
        if value not in UserRole.values:
            raise serializers.ValidationError("Invalid role.")
        return value


class UserStatusSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()

    def validate_is_active(self, value: bool) -> bool:
        request = self.context.get("request")
        instance = self.context.get("instance")
        if request and instance and instance.id == request.user.id and value is False:
            raise serializers.ValidationError(
                "You cannot deactivate your own account."
            )
        return value


class RepresentativeSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    assigned_lead_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "email",
            "phone_number",
            "role",
            "is_active",
            "assigned_lead_count",
        ]
        read_only_fields = fields
