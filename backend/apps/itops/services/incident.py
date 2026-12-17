from datetime import date

from django.db import transaction

from ..exceptions import DomainError
from ..models import Allocation, Asset, Incident


class IncidentService:
    """Breakages and how they end: repaired, replaced or written off."""

    def __init__(self, allocations):
        self.allocations = allocations

    @transaction.atomic
    def report(self, asset, on, reason, holder=None):
        if on > date.today():
            raise DomainError("Date broken can't be in the future.")
        if asset.incidents.filter(resolved_on__isnull=True).exists():
            raise DomainError(f"{asset.tag} already has an open breakage.")
        asset.move_to(Asset.Status.BROKEN)  # also rejects retired assets
        asset.save()
        return Incident.objects.create(
            asset=asset, holder=holder or asset.assigned_to, broken_on=on, reason=reason)

    @transaction.atomic
    def start_repair(self, incident):
        incident.asset.move_to(Asset.Status.REPAIR)
        incident.asset.save()
        return incident

    @transaction.atomic
    def repair(self, incident, on=None, note=""):
        asset = incident.asset
        incident.close(on or date.today(), Incident.Outcome.REPAIRED, note)
        asset.move_to(asset.settled_status())
        asset.save()
        incident.save()
        return incident

    @transaction.atomic
    def replace(self, incident, replacement, on=None, note=""):
        asset, on = incident.asset, on or date.today()
        if replacement.pk == asset.pk or replacement.type != asset.type:
            raise DomainError("The replacement must be a different asset of the same type.")
        holder = asset.assigned_to
        self._retire(asset, on)
        if holder:
            self.allocations.issue(replacement, holder, on, Allocation.IssueReason.REPLACEMENT)
        incident.close(on, Incident.Outcome.REPLACED, note, replaced_by=replacement)
        incident.save()
        return incident

    @transaction.atomic
    def write_off(self, incident, on=None, note=""):
        on = on or date.today()
        self._retire(incident.asset, on)
        incident.close(on, Incident.Outcome.WRITTEN_OFF, note)
        incident.save()
        return incident

    def _retire(self, asset, on):
        if asset.is_held:
            self.allocations.return_asset(
                asset, on, Allocation.ReturnReason.REPLACED, Allocation.Condition.DAMAGED)
        asset.move_to(Asset.Status.RETIRED)
        asset.save()
