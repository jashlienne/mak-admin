"""Thin HTTP layer: validate input, call the desk, return JSON."""
from django.contrib.auth import get_user_model
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import DomainError
from .models import Allocation, Asset, Incident, Ticket
from . import serializers as sz
from .services import AssetDesk, DashboardReport, person_name

User = get_user_model()
desk = AssetDesk()
IsStaff = permissions.IsAdminUser


def validated(serializer_class, request):
    s = serializer_class(data=request.data)
    s.is_valid(raise_exception=True)
    return s.validated_data


class DomainErrorMixin:
    """Turns broken business rules into clean 400 responses."""

    def handle_exception(self, exc):
        if isinstance(exc, DomainError):
            exc = ValidationError({"detail": [str(exc)]})
        return super().handle_exception(exc)


class StaffWritesMixin:
    """Anyone signed in can read (get_queryset limits what); only IT staff can change things."""

    def get_permissions(self):
        read = self.action in ("list", "retrieve")
        return [permissions.IsAuthenticated() if read else IsStaff()]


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


class TicketViewSet(DomainErrorMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                    mixins.CreateModelMixin, viewsets.GenericViewSet):
    serializer_class = sz.TicketSerializer
    pagination_class = None

    def get_permissions(self):
        staff_only = self.action in ("claim", "resolve", "reopen")
        return [IsStaff() if staff_only else permissions.IsAuthenticated()]

    def get_queryset(self):
        qs = Ticket.objects.select_related("reporter", "assignee", "asset")
        user = self.request.user
        return qs if user.is_staff else qs.filter(reporter=user)

    def perform_create(self, serializer):
        serializer.save(reporter=self.request.user)

    def _save(self, ticket):
        ticket.save()
        return Response(self.get_serializer(ticket).data)

    @action(detail=True, methods=["post"])
    def claim(self, request, pk=None):
        ticket = self.get_object()
        ticket.claim(request.user)
        return self._save(ticket)

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        ticket = self.get_object()
        ticket.resolve(validated(sz.NoteInput, request)["note"])
        return self._save(ticket)

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        ticket = self.get_object()
        ticket.reopen()
        return self._save(ticket)


class PeopleViewSet(DomainErrorMixin, viewsets.ViewSet):
    permission_classes = [IsStaff]

    def list(self, request):
        users = User.objects.filter(is_active=True).prefetch_related("it_assets")
        return Response([{
            "id": u.id, "name": person_name(u), "email": u.email,
            "assets": sz.AssetSerializer(u.it_assets.all(), many=True).data,
            "open_tickets": u.it_tickets.exclude(status=Ticket.Status.RESOLVED).count(),
        } for u in users])

    @action(detail=True, methods=["post"])
    def offboard(self, request, pk=None):
        user = get_object_or_404(User, pk=pk)
        d = validated(sz.OffboardInput, request)
        done = desk.offboard(user, {int(k): v for k, v in d["returns"].items()},
                             d.get("returned_on"), d["deactivate"])
        return Response(sz.AllocationSerializer(done, many=True).data)


class DashboardView(DomainErrorMixin, APIView):
    permission_classes = [IsStaff]

    def get(self, request):
        return Response(DashboardReport().build())
