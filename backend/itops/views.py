"""Thin HTTP layer: validate input, call the desk, return JSON."""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import DomainError
from .models import Allocation, Asset, HistoryEntry, Incident, Offboarding, Ticket
from . import audit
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
    """Turns broken business rules into clean 400 responses, and tells the history log who is acting."""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self._actor_token = audit.set_actor(request.user)

    def finalize_response(self, request, response, *args, **kwargs):
        token = getattr(self, "_actor_token", None)
        if token is not None:
            audit.reset_actor(token)
            self._actor_token = None
        return super().finalize_response(request, response, *args, **kwargs)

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
                   viewsets.GenericViewSet):
    serializer_class = sz.AssetSerializer
    pagination_class = None

    def get_queryset(self):
        qs = Asset.objects.select_related("assigned_to").prefetch_related(Prefetch(
            "incidents", queryset=Incident.objects.filter(resolved_on__isnull=True),
            to_attr="open_incidents"))
        user = self.request.user
        return qs if user.is_staff else qs.filter(assigned_to=user)

    def perform_create(self, serializer):
        desk.add_asset(serializer.save())

    def update(self, request, *args, **kwargs):
        asset = self.get_object()
        s = self.get_serializer(asset, data=request.data, partial=True)  # PUT and PATCH both only change what is sent
        s.is_valid(raise_exception=True)
        return Response(self.get_serializer(desk.edit_asset(asset, dict(s.validated_data))).data)

    partial_update = update

    def destroy(self, request, pk=None):
        desk.delete_asset(self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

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
        d = validated(sz.RetireInput, request)
        asset = desk.retire(self.get_object(), d.get("retired_on"), d["reason"], d["note"])
        return Response(sz.AssetSerializer(asset).data)


class AllocationViewSet(DomainErrorMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                        viewsets.GenericViewSet):
    serializer_class = sz.AllocationSerializer
    permission_classes = [IsStaff]
    pagination_class = None

    def get_queryset(self):
        qs = Allocation.objects.select_related("asset", "user")
        for param, field in (("asset", "asset_id"), ("user", "user_id")):
            if self.request.query_params.get(param):
                qs = qs.filter(**{field: self.request.query_params[param]})
        return qs

    def partial_update(self, request, pk=None):
        allocation = self.get_object()
        values = dict(validated(sz.AllocationEditInput, request))
        return Response(self.get_serializer(desk.edit_allocation(allocation, values)).data)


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

    def partial_update(self, request, pk=None):
        incident = self.get_object()
        return self._respond(desk.edit_incident(incident, dict(validated(sz.IncidentEditInput, request))))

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
        ticket = serializer.save(reporter=self.request.user)
        self._log(ticket, "ticket_opened", f"Ticket #{ticket.pk} opened: {ticket.title}",
                  {"priority": ticket.get_priority_display(), "category": ticket.get_category_display()})

    def _log(self, ticket, action, summary, details=None):
        audit.record(HistoryEntry.Category.TICKET, action, summary[:300], asset=ticket.asset,
                     person=ticket.reporter, details=details or {})

    def _save(self, ticket, action, summary, details=None):
        with transaction.atomic():
            ticket.save()
            self._log(ticket, action, summary, details)
        return Response(self.get_serializer(ticket).data)

    @action(detail=True, methods=["post"])
    def claim(self, request, pk=None):
        ticket = self.get_object()
        ticket.claim(request.user)
        return self._save(ticket, "ticket_claimed",
                          f"Ticket #{ticket.pk} taken by {person_name(request.user)}")

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        ticket = self.get_object()
        note = validated(sz.NoteInput, request)["note"]
        ticket.resolve(note)
        return self._save(ticket, "ticket_resolved", f"Ticket #{ticket.pk} resolved: {ticket.title}",
                          {"fix": note})

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        ticket = self.get_object()
        ticket.reopen()
        return self._save(ticket, "ticket_reopened", f"Ticket #{ticket.pk} reopened: {ticket.title}")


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
                             d.get("returned_on"), d["deactivate"], d["leaving_reason"],
                             d.get("last_day"), d["notes"])
        return Response(sz.AllocationSerializer(done, many=True).data)


class DashboardView(DomainErrorMixin, APIView):
    permission_classes = [IsStaff]

    def get(self, request):
        return Response(DashboardReport().build())


class OffboardingViewSet(DomainErrorMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    """People who have left: why, and their last day. Correctable."""
    serializer_class = sz.OffboardingSerializer
    permission_classes = [IsStaff]
    pagination_class = None
    queryset = Offboarding.objects.select_related("user")

    def partial_update(self, request, pk=None):
        leaving = self.get_object()
        values = dict(validated(sz.OffboardingEditInput, request))
        return Response(self.get_serializer(desk.edit_offboarding(leaving, values)).data)


class HistoryViewSet(DomainErrorMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    """The audit trail. Read-only. ?category= ?asset= ?person= ?q= ?limit= (default 300)."""
    serializer_class = sz.HistorySerializer
    permission_classes = [IsStaff]
    pagination_class = None

    def get_queryset(self):
        p = self.request.query_params
        qs = HistoryEntry.objects.all()
        for param, field in (("category", "category"), ("asset", "asset_id"), ("person", "person_id")):
            if p.get(param):
                qs = qs.filter(**{field: p[param]})
        if p.get("q"):
            q = p["q"]
            qs = qs.filter(Q(summary__icontains=q) | Q(asset_tag__icontains=q) |
                           Q(person_name__icontains=q) | Q(actor_name__icontains=q))
        try:
            limit = min(max(int(p.get("limit", 300)), 1), 2000)
        except ValueError:
            limit = 300
        return qs[:limit]
