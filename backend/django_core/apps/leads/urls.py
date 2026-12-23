from django.urls import path

from .import_views import LeadImportCommitView, LeadImportPreviewView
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
    path("import/preview/", LeadImportPreviewView.as_view(), name="lead-import-preview"),
    path("import/", LeadImportCommitView.as_view(), name="lead-import"),
    path("<uuid:id>/", LeadDetailUpdateArchiveView.as_view(), name="lead-detail"),
    path("<uuid:id>/assign/", LeadAssignView.as_view(), name="lead-assign"),
    path("<uuid:id>/activities/", LeadActivityListCreateView.as_view(), name="lead-activities"),
]
