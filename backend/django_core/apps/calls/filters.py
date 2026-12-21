"""FilterSet definitions for CallLog queries."""

import django_filters

from .models import CallLog


class CallLogFilter(django_filters.FilterSet):
    phone = django_filters.CharFilter(
        field_name="normalized_phone_number", lookup_expr="icontains"
    )
    unknown_only = django_filters.BooleanFilter(
        field_name="lead", lookup_expr="isnull"
    )
    started_after = django_filters.DateTimeFilter(
        field_name="started_at", lookup_expr="gte"
    )
    started_before = django_filters.DateTimeFilter(
        field_name="started_at", lookup_expr="lte"
    )

    class Meta:
        model = CallLog
        fields = [
            "direction",
            "status",
            "provider",
            "lead",
            "representative",
            "phone",
            "unknown_only",
            "started_after",
            "started_before",
        ]
