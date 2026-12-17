from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .. import serializers as sz
from ..models import Incident
from .common import DomainErrorMixin, IsStaff, desk, validated


class IncidentViewSet(DomainErrorMixin, mixins.ListModelMixin, mixins.CreateModelMixin,
                      viewsets.GenericViewSet):
    serializer_class = sz.IncidentSerializer
    permission_classes = [IsStaff]
    pagination_class = None
    queryset = Incident.objects.select_related("asset", "holder", "replaced_by")

    def create(self, request):
        d = validated(sz.ReportInput, request)
        incident = desk.incidents.report(d["asset"], d["broken_on"], d["reason"])
        return Response(self.get_serializer(incident).data, status=status.HTTP_201_CREATED)

    def _respond(self, incident):
        return Response(self.get_serializer(incident).data)

    @action(detail=True, methods=["post"])
    def start_repair(self, request, pk=None):
        return self._respond(desk.incidents.start_repair(self.get_object()))

    @action(detail=True, methods=["post"])
    def repair(self, request, pk=None):
        d = validated(sz.ResolveInput, request)
        return self._respond(desk.incidents.repair(self.get_object(), d.get("resolved_on"), d["resolution"]))

    @action(detail=True, methods=["post"])
    def replace(self, request, pk=None):
        d = validated(sz.ReplaceInput, request)
        return self._respond(desk.incidents.replace(
            self.get_object(), d["replacement"], d.get("resolved_on"), d["resolution"]))

    @action(detail=True, methods=["post"])
    def write_off(self, request, pk=None):
        d = validated(sz.ResolveInput, request)
        return self._respond(desk.incidents.write_off(self.get_object(), d.get("resolved_on"), d["resolution"]))
