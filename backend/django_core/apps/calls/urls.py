from django.urls import path

from .views import CallLogListView

app_name = "calls"

urlpatterns = [
    path("", CallLogListView.as_view(), name="call-list"),
]
