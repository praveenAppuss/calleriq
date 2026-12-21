from django.urls import path

from .views import LeadActivityListView, LeadDetailView, LeadListView

app_name = "leads"

urlpatterns = [
    path("", LeadListView.as_view(), name="lead-list"),
    path("<uuid:id>/", LeadDetailView.as_view(), name="lead-detail"),
    path("<uuid:id>/activities/", LeadActivityListView.as_view(), name="lead-activities"),
]
