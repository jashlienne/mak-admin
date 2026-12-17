"""Pieces shared by the views."""
from rest_framework import permissions
from rest_framework.exceptions import ValidationError

from ..exceptions import DomainError
from ..services import AssetDesk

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
