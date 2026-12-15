"""Workflows. Each class owns one job; AssetDesk composes them into the use cases the API calls."""
from datetime import date

from django.db import transaction

from .exceptions import DomainError
from .models import Allocation, Asset, Incident, Ticket


def person_name(user):
    return (user.get_full_name() or user.get_username()) if user else None


class AllocationService:
    """Who has what. The only code allowed to change Asset.assigned_to."""

    @transaction.atomic
    def issue(self, asset, user, on=None, reason=Allocation.IssueReason.NEW_HIRE, notes=""):
        if asset.status != Asset.Status.IN_STOCK:
            raise DomainError(f"{asset.tag} can't be issued: it is {asset.get_status_display().lower()}.")
        if not user.is_active:
            raise DomainError(f"{person_name(user)} is not an active user.")
        on = on or date.today()
        allocation = Allocation.objects.create(
            asset=asset, user=user, issued_on=on, issue_reason=reason, notes=notes)
        asset.move_to(Asset.Status.ASSIGNED)
        asset.assigned_to, asset.issued_on = user, on
        asset.save()
        return allocation

    @transaction.atomic
    def return_asset(self, asset, on=None, reason=Allocation.ReturnReason.OTHER,
                     condition=Allocation.Condition.GOOD):
        allocation = asset.allocations.select_for_update().filter(returned_on__isnull=True).first()
        if not allocation:
            raise DomainError(f"{asset.tag} isn't with anyone.")
        if condition == Allocation.Condition.DAMAGED and asset.status == Asset.Status.ASSIGNED:
            raise DomainError("Report the breakage before returning a damaged asset.")
        allocation.close(on or date.today(), reason, condition)
        allocation.save()
        asset.assigned_to = asset.issued_on = None
        if asset.status == Asset.Status.ASSIGNED:
            asset.move_to(Asset.Status.IN_STOCK)
        asset.save()
        return allocation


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


class DashboardReport:
    """Read-only numbers for the IT dashboard."""
    TRACKED = ("laptop", "charger", "access_card")

    def inventory(self):
        inv = {t: dict.fromkeys(("total", "in_stock", "assigned", "broken", "repair"), 0)
               for t in self.TRACKED}
        for a in Asset.objects.exclude(status=Asset.Status.RETIRED).values("type", "status"):
            if a["type"] in inv:
                inv[a["type"]]["total"] += 1
                inv[a["type"]][a["status"]] += 1
        return inv

    def open_incidents(self):
        rows = Incident.objects.filter(resolved_on__isnull=True).select_related("asset", "holder")
        return [{"id": i.id, "asset_tag": i.asset.tag, "asset_type": i.asset.type,
                 "holder": person_name(i.holder), "broken_on": i.broken_on, "reason": i.reason}
                for i in rows]

    def tickets(self):
        active = Ticket.objects.exclude(status=Ticket.Status.RESOLVED)
        return {"open": active.filter(status=Ticket.Status.OPEN).count(),
                "in_progress": active.filter(status=Ticket.Status.IN_PROGRESS).count(),
                "high": active.filter(priority=Ticket.Priority.HIGH).count()}

    def breakages_by_person(self):
        people = {}
        for i in Incident.objects.select_related("holder", "asset"):
            row = people.setdefault(i.holder_id or 0, {
                "name": person_name(i.holder) or "Unassigned",
                "laptop": 0, "charger": 0, "other": 0, "total": 0})
            row[i.asset.type if i.asset.type in ("laptop", "charger") else "other"] += 1
            row["total"] += 1
        return sorted(people.values(), key=lambda r: -r["total"])

    def build(self):
        return {"inventory": self.inventory(), "tickets": self.tickets(),
                "open_incidents": self.open_incidents(),
                "breakages_by_person": self.breakages_by_person()}
