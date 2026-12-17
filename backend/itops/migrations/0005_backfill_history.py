"""Seeds the history log from records that existed before the log did (loans, breakages, tickets)."""
from datetime import datetime, time

from django.db import migrations
from django.utils import timezone


def noon(day):
    return timezone.make_aware(datetime.combine(day, time(12, 0)))


def name(user):
    if not user:
        return ""
    return f"{user.first_name} {user.last_name}".strip() or user.username  # historical models have no methods


def backfill(apps, schema_editor):
    Entry = apps.get_model("itops", "HistoryEntry")
    Allocation = apps.get_model("itops", "Allocation")
    Incident = apps.get_model("itops", "Incident")
    Ticket = apps.get_model("itops", "Ticket")
    if Entry.objects.exists():
        return
    rows = []

    def add(at, category, action, summary, asset=None, person=None, details=None):
        rows.append(Entry(at=at, category=category, action=action, summary=summary[:300],
                          asset=asset, asset_tag=asset.tag if asset else "",
                          person=person, person_name=name(person),
                          details={**(details or {}), "backfilled": True}))

    for a in Allocation.objects.select_related("asset", "user"):
        add(noon(a.issued_on), "loan", "asset_issued", f"{a.asset.tag} issued to {name(a.user)}",
            a.asset, a.user, {"date": str(a.issued_on)})
        if a.returned_on:
            add(noon(a.returned_on), "loan", "asset_returned",
                f"{a.asset.tag} returned by {name(a.user)} ({a.return_condition or 'good'})",
                a.asset, a.user, {"date": str(a.returned_on), "reason": a.return_reason})
    for i in Incident.objects.select_related("asset", "holder"):
        add(noon(i.broken_on), "breakage", "breakage_reported",
            f"{i.asset.tag} reported broken: {i.reason}", i.asset, i.holder, {"date": str(i.broken_on)})
        if i.resolved_on:
            add(noon(i.resolved_on), "breakage", f"breakage_{i.outcome or 'closed'}",
                f"{i.asset.tag} {(i.outcome or 'closed').replace('_', ' ')}", i.asset, i.holder,
                {"date": str(i.resolved_on), "note": i.resolution})
    for t in Ticket.objects.select_related("reporter", "asset"):
        add(t.created_at, "ticket", "ticket_opened", f"Ticket #{t.pk} opened: {t.title}",
            t.asset, t.reporter)
        if t.resolved_at:
            add(t.resolved_at, "ticket", "ticket_resolved", f"Ticket #{t.pk} resolved: {t.title}",
                t.asset, t.reporter, {"fix": t.resolution})
    Entry.objects.bulk_create(rows)


class Migration(migrations.Migration):
    dependencies = [("itops", "0004_history_offboarding_retire")]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
