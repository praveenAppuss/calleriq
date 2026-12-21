"""Root URL configuration for CallerIQ Django Core."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.common.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/leads/", include("apps.leads.urls")),
    path("api/v1/pipelines/", include("apps.pipelines.urls")),
    path("api/v1/calls/", include("apps.calls.urls")),
    path("api/v1/activities/", include("apps.activities.urls")),
]
