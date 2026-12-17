"""Workflows. Each class owns one job; AssetDesk composes them into the use cases the API calls."""
from .people import person_name
from .allocation import AllocationService
from .incident import IncidentService
from .desk import AssetDesk
from .dashboard import DashboardReport

__all__ = [
    "AllocationService",
    "AssetDesk",
    "DashboardReport",
    "IncidentService",
    "person_name",
]
