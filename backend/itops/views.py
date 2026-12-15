from django.contrib.auth import get_user_model
from rest_framework import mixins, permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Asset, Ticket
from .serializers import AssetSerializer, TicketSerializer


class AssetViewSet(viewsets.ModelViewSet):
    serializer_class = AssetSerializer
    pagination_class = None

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        return [permissions.IsAdminUser()]

    def get_queryset(self):
        qs = Asset.objects.all()
        user = self.request.user
        return qs if user.is_staff else qs.filter(assigned_to=user)


class TicketViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                    mixins.CreateModelMixin, mixins.UpdateModelMixin,
                    viewsets.GenericViewSet):
    serializer_class = TicketSerializer
    pagination_class = None

    def get_permissions(self):
        if self.action in ("update", "partial_update"):
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        qs = Ticket.objects.select_related("reporter", "asset")
        user = self.request.user
        return qs if user.is_staff else qs.filter(reporter=user)

    def perform_create(self, serializer):
        serializer.save(reporter=self.request.user)


class OverviewView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        users = (get_user_model().objects.filter(is_active=True)
                 .prefetch_related("it_assets", "it_tickets__asset", "it_tickets__reporter"))
        context = {"request": request}
        return Response([
            {
                "id": u.id,
                "name": u.get_full_name() or u.get_username(),
                "assets": AssetSerializer(u.it_assets.all(), many=True).data,
                "tickets": TicketSerializer(
                    [t for t in u.it_tickets.all() if t.status != "resolved"],
                    many=True, context=context,
                ).data,
            }
            for u in users
        ])
