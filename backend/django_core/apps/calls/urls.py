from django.urls import path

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
]
