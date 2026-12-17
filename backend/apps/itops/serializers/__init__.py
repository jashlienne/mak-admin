"""API input and output shapes."""
from .asset import AssetSerializer
from .allocation import AllocationSerializer, IssueInput, OffboardInput, ReturnInput
from .incident import IncidentSerializer, ReplaceInput, ReportInput, ResolveInput
from .ticket import NoteInput, TicketSerializer

__all__ = [
    "AllocationSerializer",
    "AssetSerializer",
    "IncidentSerializer",
    "IssueInput",
    "NoteInput",
    "OffboardInput",
    "ReplaceInput",
    "ReportInput",
    "ResolveInput",
    "ReturnInput",
    "TicketSerializer",
]
