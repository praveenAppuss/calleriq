from django.urls import path

from .views import PipelineListView

app_name = "pipelines"

urlpatterns = [
    path("", PipelineListView.as_view(), name="pipeline-list"),
]
