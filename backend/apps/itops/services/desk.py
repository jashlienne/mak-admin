from datetime import date

from django.db import transaction

from ..exceptions import DomainError
from ..models import Allocation, Asset
from .allocation import AllocationService
from .incident import IncidentService


class AssetDesk:
    """The use cases the IT admin performs. Views talk to this and nothing lower."""

    def __init__(self, allocations=None, incidents=None):
        self.allocations = allocations or AllocationService()
        self.incidents = incidents or IncidentService(self.allocations)

    def issue(self, asset, user, on=None, reason=Allocation.IssueReason.NEW_HIRE):
        return self.allocations.issue(asset, user, on, reason)

    @transaction.atomic
    def return_asset(self, asset, condition=Allocation.Condition.GOOD, on=None,
                     reason=Allocation.ReturnReason.OTHER, note=""):
        """A damaged return is also a breakage, so it lands in the incident log."""
        if condition == Allocation.Condition.DAMAGED and asset.status == Asset.Status.ASSIGNED:
            self.incidents.report(asset, on or date.today(), note or "Returned damaged")
        return self.allocations.return_asset(asset, on, reason, condition)

    def retire(self, asset):
        if asset.is_held:
            raise DomainError("Return the asset before retiring it.")
        asset.move_to(Asset.Status.RETIRED)
        asset.save()
        return asset

    @transaction.atomic
    def offboard(self, user, conditions, on=None, deactivate=False):
        """Everything the person holds must be accounted for: conditions = {asset_id: condition}."""
        held = list(Asset.objects.select_for_update().filter(assigned_to=user))
        missing = [a.tag for a in held if a.id not in conditions]
        if missing:
            raise DomainError(f"Not accounted for: {', '.join(missing)}")
        done = [self.return_asset(a, conditions[a.id], on, Allocation.ReturnReason.OFFBOARDING,
                                  "Returned damaged at offboarding") for a in held]
        if deactivate:
            user.is_active = False
            user.save(update_fields=["is_active"])
        return done
