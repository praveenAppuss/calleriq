from django.urls import path

from .integration_views import (
    TelephonyIntegrationListView,
    TelephonyIntegrationUpdateView,
)
from .routing_views import (
    CallAcceptView,
    CallCreateLeadView,
    CallEndView,
    CallEscalateView,
    CallRejectView,
    SimulatorLeadsView,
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
    path("simulator/leads/", SimulatorLeadsView.as_view(), name="simulator-leads"),
    path("<uuid:id>/accept/", CallAcceptView.as_view(), name="call-accept"),
    path("<uuid:id>/reject/", CallRejectView.as_view(), name="call-reject"),
    path("<uuid:id>/end/", CallEndView.as_view(), name="call-end"),
    path("<uuid:id>/escalate/", CallEscalateView.as_view(), name="call-escalate"),
    path("<uuid:id>/create-lead/", CallCreateLeadView.as_view(), name="call-create-lead"),
    path("integrations/", TelephonyIntegrationListView.as_view(), name="integration-list"),
    path(
        "integrations/<str:provider>/",
        TelephonyIntegrationUpdateView.as_view(),
        name="integration-update",
    ),
]
