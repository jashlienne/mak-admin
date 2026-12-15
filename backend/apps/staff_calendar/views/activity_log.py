from rest_framework.generics import ListAPIView

from ..models import ActivityLog
from ..permissions import IsStaffMember
from ..serializers import ActivityLogSerializer


class ActivityLogListView(ListAPIView):
    serializer_class = ActivityLogSerializer
    permission_classes = [IsStaffMember]

    def get_queryset(self):
        return ActivityLog.objects.select_related("actor")[:200]
