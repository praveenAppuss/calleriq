"""URL routes for sales representative endpoints."""

from django.urls import path

from .user_views import RepresentativeListView

app_name = "representatives"

urlpatterns = [
    path("", RepresentativeListView.as_view(), name="representative-list"),
]
