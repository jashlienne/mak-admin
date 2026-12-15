from rest_framework import serializers, viewsets

from ..models import Event
from ..permissions import IsOwnerOrReadOnly, IsStaffMember
from ..serializers import EventSerializer
from ..services.event_service import EventService


class EventRangeSerializer(serializers.Serializer):
    start = serializers.DateTimeField(required=False)
    end = serializers.DateTimeField(required=False)


class EventViewSet(viewsets.ModelViewSet):
    serializer_class = EventSerializer
    permission_classes = [IsStaffMember, IsOwnerOrReadOnly]

    def get_queryset(self):
        queryset = Event.objects.select_related("created_by").prefetch_related("created_by__groups")
        if self.action != "list":
            return queryset
        params = EventRangeSerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        # Keep every event that overlaps the visible range.
        if "start" in params.validated_data:
            queryset = queryset.filter(ends_at__gte=params.validated_data["start"])
        if "end" in params.validated_data:
            queryset = queryset.filter(starts_at__lt=params.validated_data["end"])
        return queryset

    def perform_destroy(self, instance):
        EventService(self.request.user).delete(instance)
