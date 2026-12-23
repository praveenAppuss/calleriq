"""URL routes for authentication endpoints."""

from django.urls import path

from .availability_views import AvailabilityUpdateView
from .auth_views import (
    ChangePasswordView,
    CurrentUserView,
    LoginView,
    LogoutView,
    ThrottledTokenRefreshView,
)

app_name = "accounts"

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("token/refresh/", ThrottledTokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", CurrentUserView.as_view(), name="me"),
    path("availability/", AvailabilityUpdateView.as_view(), name="availability"),
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
]
