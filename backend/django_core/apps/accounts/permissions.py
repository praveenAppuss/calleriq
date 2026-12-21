"""Reusable Role-Based Access Control (RBAC) permission classes for CallerIQ."""

from rest_framework.permissions import BasePermission

from .models import UserRole


def _is_authenticated_active(user) -> bool:
    return bool(user and user.is_authenticated and user.is_active)


class IsAdmin(BasePermission):
    """Allows access strictly to active ADMIN users."""

    message = "Admin privileges are required for this action."

    def has_permission(self, request, view) -> bool:
        return (
            _is_authenticated_active(request.user)
            and request.user.role == UserRole.ADMIN
        )


class IsAdminOrManager(BasePermission):
    """Allows access to active ADMIN and MANAGER users."""

    message = "Admin or Manager privileges are required for this action."

    def has_permission(self, request, view) -> bool:
        return (
            _is_authenticated_active(request.user)
            and request.user.role in {UserRole.ADMIN, UserRole.MANAGER}
        )


class IsSalesRepOrAbove(BasePermission):
    """Allows access to any active CallerIQ CRM role."""

    message = "An active CallerIQ account is required."

    def has_permission(self, request, view) -> bool:
        return (
            _is_authenticated_active(request.user)
            and request.user.role
            in {UserRole.ADMIN, UserRole.MANAGER, UserRole.SALES_REP}
        )


class CanAccessLeadObject(BasePermission):
    """Object-level guard: SALES_REP may only access their assigned leads."""

    message = "You do not have permission to access this lead."

    def has_object_permission(self, request, view, obj) -> bool:
        if not _is_authenticated_active(request.user):
            return False
        if request.user.role in {UserRole.ADMIN, UserRole.MANAGER}:
            return True
        return obj.assigned_to_id == request.user.id


class CanAccessCallObject(BasePermission):
    """Object-level guard: SALES_REP may only access calls they handled."""

    message = "You do not have permission to access this call record."

    def has_object_permission(self, request, view, obj) -> bool:
        if not _is_authenticated_active(request.user):
            return False
        if request.user.role in {UserRole.ADMIN, UserRole.MANAGER}:
            return True
        return obj.representative_id == request.user.id
