from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .. import serializers as sz
from ..models import Ticket
from .common import DomainErrorMixin, IsStaff, validated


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
