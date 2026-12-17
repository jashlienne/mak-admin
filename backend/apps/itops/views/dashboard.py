from rest_framework.response import Response
from rest_framework.views import APIView

from ..services import DashboardReport
from .common import DomainErrorMixin, IsStaff


class DashboardView(DomainErrorMixin, APIView):
    permission_classes = [IsStaff]

    def get(self, request):
        return Response(DashboardReport().build())
