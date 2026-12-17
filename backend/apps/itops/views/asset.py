from django.db.models import Prefetch
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .. import serializers as sz
from ..models import Asset, Incident
from .common import DomainErrorMixin, StaffWritesMixin, desk, validated


class AssetViewSet(DomainErrorMixin, StaffWritesMixin, mixins.ListModelMixin,
                   mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                   mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = sz.AssetSerializer
    pagination_class = None

    def get_queryset(self):
        qs = Asset.objects.select_related("assigned_to").prefetch_related(Prefetch(
            "incidents", queryset=Incident.objects.filter(resolved_on__isnull=True),
            to_attr="open_incidents"))
        user = self.request.user
        return qs if user.is_staff else qs.filter(assigned_to=user)

    @action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        d = validated(sz.IssueInput, request)
        allocation = desk.issue(self.get_object(), d["user"], d.get("issued_on"), d["reason"])
        return Response(sz.AllocationSerializer(allocation).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="return")
    def give_back(self, request, pk=None):
        d = validated(sz.ReturnInput, request)
        allocation = desk.return_asset(self.get_object(), d["condition"], d.get("returned_on"),
                                       d["reason"], d["note"])
        return Response(sz.AllocationSerializer(allocation).data)

    @action(detail=True, methods=["post"])
    def retire(self, request, pk=None):
        return Response(sz.AssetSerializer(desk.retire(self.get_object())).data)
