from django.urls import path

from .views import (
    LeadActivityListCreateView,
    LeadAssignView,
    LeadDetailUpdateArchiveView,
    LeadListCreateView,
    LeadLookupView,
)

app_name = "leads"

urlpatterns = [
    path("", LeadListCreateView.as_view(), name="lead-list"),
    path("lookup/", LeadLookupView.as_view(), name="lead-lookup"),
    path("<uuid:id>/", LeadDetailUpdateArchiveView.as_view(), name="lead-detail"),
    path("<uuid:id>/assign/", LeadAssignView.as_view(), name="lead-assign"),
    path("<uuid:id>/activities/", LeadActivityListCreateView.as_view(), name="lead-activities"),
]
