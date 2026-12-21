"""URL routes for user management endpoints."""

from django.urls import path

from .user_views import (
    UserDetailUpdateView,
    UserListCreateView,
    UserStatusUpdateView,
)

app_name = "users"

urlpatterns = [
    path("", UserListCreateView.as_view(), name="user-list-create"),
    path("<uuid:id>/", UserDetailUpdateView.as_view(), name="user-detail-update"),
    path("<uuid:id>/status/", UserStatusUpdateView.as_view(), name="user-status"),
]
