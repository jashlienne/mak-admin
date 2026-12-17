from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .. import serializers as sz
from ..models import Ticket
from ..services import person_name
from .common import DomainErrorMixin, IsStaff, desk, validated

User = get_user_model()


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
