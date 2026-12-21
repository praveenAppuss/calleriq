"""Root URL configuration for CallerIQ Django Core."""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/", include("apps.common.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/users/", include("apps.accounts.user_urls")),
    path("api/v1/representatives/", include("apps.accounts.rep_urls")),
    path("api/v1/leads/", include("apps.leads.urls")),
    path("api/v1/pipelines/", include("apps.pipelines.urls")),
    path("api/v1/calls/", include("apps.calls.urls")),
    path("api/v1/activities/", include("apps.activities.urls")),
]
