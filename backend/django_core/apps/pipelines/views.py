"""DRF views for Pipeline read endpoints."""

from django.db.models import Count
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics
from rest_framework.permissions import IsAuthenticated

from .models import Pipeline
from .serializers import PipelineSerializer


@extend_schema(summary="List sales pipelines", tags=["Pipelines"])
class PipelineListView(generics.ListAPIView):
    """Returns paginated pipelines with lead counts, supporting filtering and search."""

    serializer_class = PipelineSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at", "source_type"]
    ordering = ["name"]

    def get_queryset(self):
        qs = Pipeline.objects.annotate(lead_count=Count("leads"))
        source_type = self.request.query_params.get("source_type")
        is_active = self.request.query_params.get("is_active")
        if source_type:
            qs = qs.filter(source_type=source_type.upper())
        if is_active in {"true", "false"}:
            qs = qs.filter(is_active=(is_active == "true"))
        return qs
