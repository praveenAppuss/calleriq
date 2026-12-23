"""DRF views for complete Pipeline management with safe deactivation."""

from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics, status
from rest_framework.response import Response

from apps.accounts.permissions import IsAdmin, IsSalesRepOrAbove

from .models import Pipeline
from .serializers import PipelineSerializer


class PipelineListCreateView(generics.ListCreateAPIView):
    """GET: All active CRM roles can view pipelines. POST: ADMIN creates pipeline."""

    serializer_class = PipelineSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at", "source_type"]
    ordering = ["name"]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdmin()]
        return [IsSalesRepOrAbove()]

    def get_queryset(self):
        qs = Pipeline.objects.filter(is_demo=False).annotate(
            lead_count=Count("leads", filter=Q(leads__is_demo=False))
        )
        source_type = self.request.query_params.get("source_type")
        is_active = self.request.query_params.get("is_active")
        if source_type:
            qs = qs.filter(source_type=source_type.upper())
        if is_active in {"true", "false"}:
            qs = qs.filter(is_active=(is_active == "true"))
        return qs

    @extend_schema(summary="List sales pipelines", tags=["Pipelines"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(summary="Create pipeline (Admin only)", tags=["Pipelines"])
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class PipelineDetailUpdateDeleteView(generics.RetrieveUpdateDestroyAPIView):
    """GET: view pipeline. PATCH/DELETE (safe deactivation): ADMIN only."""

    http_method_names = ["get", "patch", "delete", "head", "options"]
    serializer_class = PipelineSerializer
    lookup_field = "id"

    def get_permissions(self):
        if self.request.method in {"PATCH", "DELETE"}:
            return [IsAdmin()]
        return [IsSalesRepOrAbove()]

    def get_queryset(self):
        return Pipeline.objects.filter(is_demo=False).annotate(
            lead_count=Count("leads", filter=Q(leads__is_demo=False))
        )

    @extend_schema(summary="Retrieve pipeline details", tags=["Pipelines"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(summary="Update pipeline (Admin only)", tags=["Pipelines"])
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @extend_schema(summary="Deactivate or delete pipeline safely (Admin only)", tags=["Pipelines"])
    def delete(self, request, *args, **kwargs):
        pipeline = self.get_object()
        if pipeline.leads.exists():
            pipeline.is_active = False
            pipeline.save(update_fields=["is_active", "updated_at"])
            return Response(
                {
                    "detail": "Pipeline has existing leads and was deactivated instead of deleted.",
                    "id": str(pipeline.id),
                    "is_active": False,
                },
                status=status.HTTP_200_OK,
            )
        pipeline.delete()
        return Response(
            {"detail": "Pipeline deleted successfully."},
            status=status.HTTP_200_OK,
        )
