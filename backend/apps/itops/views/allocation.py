from rest_framework import viewsets

from .. import serializers as sz
from ..models import Allocation
from .common import DomainErrorMixin, IsStaff


class AllocationViewSet(DomainErrorMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = sz.AllocationSerializer
    permission_classes = [IsStaff]
    pagination_class = None

    def get_queryset(self):
        qs = Allocation.objects.select_related("asset", "user")
        for param, field in (("asset", "asset_id"), ("user", "user_id")):
            if self.request.query_params.get(param):
                qs = qs.filter(**{field: self.request.query_params[param]})
        return qs
