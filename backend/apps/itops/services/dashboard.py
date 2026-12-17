from ..models import Asset, Incident, Ticket
from .people import person_name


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
