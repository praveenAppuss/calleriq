"""FilterSet definitions for Lead queries."""

import django_filters

from .models import Lead


class LeadFilter(django_filters.FilterSet):
    phone = django_filters.CharFilter(
        field_name="normalized_phone_number", lookup_expr="icontains"
    )
    created_after = django_filters.DateTimeFilter(
        field_name="created_at", lookup_expr="gte"
    )
    created_before = django_filters.DateTimeFilter(
        field_name="created_at", lookup_expr="lte"
    )

    class Meta:
        model = Lead
        fields = ["status", "pipeline", "assigned_to", "phone", "created_after", "created_before"]
