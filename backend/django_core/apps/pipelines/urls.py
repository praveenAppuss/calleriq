from django.urls import path

from .views import PipelineDetailUpdateDeleteView, PipelineListCreateView

app_name = "pipelines"

urlpatterns = [
    path("", PipelineListCreateView.as_view(), name="pipeline-list"),
    path("<uuid:id>/", PipelineDetailUpdateDeleteView.as_view(), name="pipeline-detail"),
]
