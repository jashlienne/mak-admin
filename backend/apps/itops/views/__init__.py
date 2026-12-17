"""Thin HTTP layer: validate input, call the desk, return JSON."""
from .asset import AssetViewSet
from .allocation import AllocationViewSet
from .incident import IncidentViewSet
from .ticket import TicketViewSet
from .people import PeopleViewSet
from .dashboard import DashboardView

__all__ = [
    "AllocationViewSet",
    "AssetViewSet",
    "DashboardView",
    "IncidentViewSet",
    "PeopleViewSet",
    "TicketViewSet",
]
