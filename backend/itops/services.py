"""Workflows. Each class owns one job; AssetDesk composes them into the use cases the API calls."""
from datetime import date

from django.db import transaction

from . import audit
from .exceptions import DomainError
from .models import Allocation, Asset, HistoryEntry, Incident, Offboarding, Ticket

LOAN, BREAKAGE, ASSET, PERSON = (HistoryEntry.Category.LOAN, HistoryEntry.Category.BREAKAGE,
                                 HistoryEntry.Category.ASSET, HistoryEntry.Category.PERSON)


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
        audit.record(LOAN, "asset_issued", f"{asset.tag} issued to {person_name(user)}",
                     asset=asset, person=user,
                     details={"date": str(on), "reason": allocation.get_issue_reason_display(),
                              "note": notes})
        return allocation

    @transaction.atomic
    def return_asset(self, asset, on=None, reason=Allocation.ReturnReason.OTHER,
                     condition=Allocation.Condition.GOOD):
        allocation = asset.allocations.select_for_update().filter(returned_on__isnull=True).first()
        if not allocation:
            raise DomainError(f"{asset.tag} isn't with anyone.")
        if condition == Allocation.Condition.DAMAGED and asset.status == Asset.Status.ASSIGNED:
            raise DomainError("Report the breakage before returning a damaged asset.")
        holder = allocation.user
        allocation.close(on or date.today(), reason, condition)
        allocation.save()
        asset.assigned_to = asset.issued_on = None
        if asset.status == Asset.Status.ASSIGNED:
            asset.move_to(Asset.Status.IN_STOCK)
        asset.save()
        audit.record(LOAN, "asset_returned",
                     f"{asset.tag} returned by {person_name(holder)} ({allocation.get_return_condition_display().lower()})",
                     asset=asset, person=holder,
                     details={"date": str(allocation.returned_on),
                              "reason": allocation.get_return_reason_display(),
                              "condition": allocation.get_return_condition_display()})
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
        incident = Incident.objects.create(
            asset=asset, holder=holder or asset.assigned_to, broken_on=on, reason=reason)
        audit.record(BREAKAGE, "breakage_reported", f"{asset.tag} reported broken: {reason}"[:300],
                     asset=asset, person=incident.holder, details={"date": str(on)})
        return incident

    @transaction.atomic
    def start_repair(self, incident):
        incident.asset.move_to(Asset.Status.REPAIR)
        incident.asset.save()
        audit.record(BREAKAGE, "repair_started", f"Repair started on {incident.asset.tag}",
                     asset=incident.asset, person=incident.holder)
        return incident

    @transaction.atomic
    def repair(self, incident, on=None, note=""):
        asset = incident.asset
        incident.close(on or date.today(), Incident.Outcome.REPAIRED, note)
        asset.move_to(asset.settled_status())
        asset.save()
        incident.save()
        audit.record(BREAKAGE, "breakage_repaired", f"{asset.tag} repaired", asset=asset,
                     person=incident.holder, details={"date": str(incident.resolved_on), "note": note})
        return incident

    @transaction.atomic
    def replace(self, incident, replacement, on=None, note=""):
        asset, on = incident.asset, on or date.today()
        if replacement.pk == asset.pk or replacement.type != asset.type:
            raise DomainError("The replacement must be a different asset of the same type.")
        holder = asset.assigned_to
        self._retire(asset, on, Asset.RetireReason.REPLACED)
        if holder:
            self.allocations.issue(replacement, holder, on, Allocation.IssueReason.REPLACEMENT)
        incident.close(on, Incident.Outcome.REPLACED, note, replaced_by=replacement)
        incident.save()
        audit.record(BREAKAGE, "breakage_replaced", f"{asset.tag} replaced by {replacement.tag}",
                     asset=asset, person=holder,
                     details={"date": str(on), "replacement": replacement.tag, "note": note})
        return incident

    @transaction.atomic
    def write_off(self, incident, on=None, note=""):
        on = on or date.today()
        self._retire(incident.asset, on, Asset.RetireReason.WRITTEN_OFF)
        incident.close(on, Incident.Outcome.WRITTEN_OFF, note)
        incident.save()
        audit.record(BREAKAGE, "breakage_written_off", f"{incident.asset.tag} written off",
                     asset=incident.asset, person=incident.holder,
                     details={"date": str(on), "note": note})
        return incident

    def _retire(self, asset, on, reason):
        if asset.is_held:
            self.allocations.return_asset(
                asset, on, Allocation.ReturnReason.REPLACED, Allocation.Condition.DAMAGED)
        asset.move_to(Asset.Status.RETIRED)
        asset.retired_on, asset.retired_reason = on, reason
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

    @transaction.atomic
    def add_asset(self, asset):
        """Called after the serializer has saved a new asset."""
        audit.record(ASSET, "asset_added", f"{asset.tag} added to inventory ({asset.get_type_display()})",
                     asset=asset, details={"name": asset.name, "serial": asset.serial_number,
                                           "purchased": str(asset.purchased_on or "")})
        return asset

    @transaction.atomic
    def edit_asset(self, asset, values):
        changes = audit.diff(asset, values)
        for field, value in values.items():
            setattr(asset, field, value)
        asset.save()
        if changes:
            audit.record(ASSET, "asset_edited", f"{asset.tag} details changed",
                         asset=asset, details={"changes": changes})
        return asset

    @transaction.atomic
    def retire(self, asset, on=None, reason=Asset.RetireReason.OTHER, note=""):
        """Take an asset out of the fleet for good. The record stays so history still reads."""
        if asset.is_held:
            raise DomainError("Return the asset before retiring it.")
        if asset.incidents.filter(resolved_on__isnull=True).exists():
            raise DomainError("This asset has an open breakage. Write it off or repair it instead.")
        on = on or date.today()
        asset.move_to(Asset.Status.RETIRED)
        asset.retired_on, asset.retired_reason = on, reason
        asset.save()
        audit.record(ASSET, "asset_retired",
                     f"{asset.tag} retired ({asset.get_retired_reason_display().lower()})",
                     asset=asset, details={"date": str(on), "reason": asset.get_retired_reason_display(),
                                           "note": note})
        return asset

    @transaction.atomic
    def delete_asset(self, asset):
        """Only for entries made by mistake. Anything with history must be retired instead."""
        if asset.allocations.exists() or asset.incidents.exists():
            raise DomainError(f"{asset.tag} has history, so it can't be deleted. Retire it instead.")
        audit.record(ASSET, "asset_deleted", f"{asset.tag} deleted (added by mistake)",
                     details={"tag": asset.tag, "name": asset.name,
                              "type": asset.get_type_display()})
        asset.delete()

    @transaction.atomic
    def edit_allocation(self, allocation, values):
        """Correct a loan record: dates, reasons, condition, notes."""
        if allocation.is_open:
            if values.get("returned_on") or values.get("return_reason") or values.get("return_condition"):
                raise DomainError("This asset is still out. Use Return to close the loan.")
            for f in ("returned_on", "return_reason", "return_condition"):
                values.pop(f, None)
        elif "returned_on" in values and values["returned_on"] is None:
            raise DomainError("A returned asset needs a return date.")
        issued = values.get("issued_on", allocation.issued_on)
        returned = values.get("returned_on", allocation.returned_on)
        if returned and returned < issued:
            raise DomainError("Return date can't be before the issue date.")
        if returned and returned > date.today():
            raise DomainError("Return date can't be in the future.")
        end = returned or date.max
        for other in allocation.asset.allocations.exclude(pk=allocation.pk):
            if other.issued_on < end and issued < (other.returned_on or date.max):
                raise DomainError(f"These dates overlap another loan of {allocation.asset.tag} "
                                  f"({other.user.get_username()}, {other.issued_on}).")
        changes = audit.diff(allocation, values)
        for field, value in values.items():
            setattr(allocation, field, value)
        allocation.save()
        if allocation.is_open and "issued_on" in changes:
            allocation.asset.issued_on = allocation.issued_on
            allocation.asset.save(update_fields=["issued_on"])
        if changes:
            audit.record(LOAN, "loan_edited",
                         f"Loan of {allocation.asset.tag} to {person_name(allocation.user)} corrected",
                         asset=allocation.asset, person=allocation.user, details={"changes": changes})
        return allocation

    @transaction.atomic
    def edit_incident(self, incident, values):
        """Correct a breakage record: dates and wording."""
        if incident.is_open and values.get("resolved_on"):
            raise DomainError("This breakage is still open. Repair, replace or write it off to close it.")
        if incident.is_open:
            values.pop("resolved_on", None)
            values.pop("resolution", None)
        elif "resolved_on" in values and values["resolved_on"] is None:
            raise DomainError("A closed breakage needs a resolved date.")
        broke = values.get("broken_on", incident.broken_on)
        if broke > date.today():
            raise DomainError("Date broken can't be in the future.")
        done = values.get("resolved_on", incident.resolved_on)
        if done and done < broke:
            raise DomainError("Resolved date can't be before the date it broke.")
        changes = audit.diff(incident, values)
        for field, value in values.items():
            setattr(incident, field, value)
        incident.save()
        if changes:
            audit.record(BREAKAGE, "breakage_edited", f"Breakage of {incident.asset.tag} corrected",
                         asset=incident.asset, person=incident.holder, details={"changes": changes})
        return incident

    @transaction.atomic
    def edit_offboarding(self, offboarding, values):
        changes = audit.diff(offboarding, values)
        for field, value in values.items():
            setattr(offboarding, field, value)
        offboarding.save()
        if changes:
            audit.record(PERSON, "leaving_edited",
                         f"Leaving details for {person_name(offboarding.user)} corrected",
                         person=offboarding.user, details={"changes": changes})
        return offboarding

    @transaction.atomic
    def offboard(self, user, conditions, on=None, deactivate=False,
                 leaving_reason=Offboarding.Reason.OTHER, last_day=None, notes=""):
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
        leaving = Offboarding.objects.create(
            user=user, reason=leaving_reason, last_day=last_day or on or date.today(), notes=notes)
        audit.record(PERSON, "person_offboarded",
                     f"{person_name(user)} offboarded ({leaving.get_reason_display().lower()}), "
                     f"{len(held)} asset{'s' if len(held) != 1 else ''} returned",
                     person=user, details={"last_day": str(leaving.last_day),
                                           "reason": leaving.get_reason_display(),
                                           "assets": [a.tag for a in held],
                                           "account_deactivated": bool(deactivate), "note": notes})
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
