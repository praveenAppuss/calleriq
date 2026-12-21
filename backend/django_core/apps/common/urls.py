from django.urls import path

from .dashboard_views import DashboardSummaryView
from .views import HealthCheckView

app_name = "common"

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("dashboard/summary/", DashboardSummaryView.as_view(), name="dashboard-summary"),
]
