from django.urls import path

from .integration_views import (
    TelephonyIntegrationListView,
    TelephonyIntegrationUpdateView,
)
from .views import (
    CallLogListView,
    InternalCallEventIngestView,
    ScreenPopLookupView,
)

app_name = "calls"

urlpatterns = [
    path("", CallLogListView.as_view(), name="call-list"),
    path("internal/events/", InternalCallEventIngestView.as_view(), name="internal-event-ingest"),
    path("screen-pop/lookup/", ScreenPopLookupView.as_view(), name="screen-pop-lookup"),
    path("integrations/", TelephonyIntegrationListView.as_view(), name="integration-list"),
    path(
        "integrations/<str:provider>/",
        TelephonyIntegrationUpdateView.as_view(),
        name="integration-update",
    ),
]
