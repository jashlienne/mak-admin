"""The history tracker. Workflows call record(); the API view sets who is acting.

The actor lives in a ContextVar so services don't need an extra argument everywhere.
Call record() inside the same transaction as the change, so a rolled-back change
leaves no history behind.
"""
from contextvars import ContextVar

from django.utils import timezone

from .models import HistoryEntry

_actor = ContextVar("it_actor", default=None)


def set_actor(user):
    return _actor.set(user if getattr(user, "is_authenticated", False) else None)


def reset_actor(token):
    _actor.reset(token)


def name_of(user):
    return (user.get_full_name() or user.get_username()) if user else ""


def diff(instance, new_values):
    """{field: [old, new]} for every field whose value really changes."""
    out = {}
    for field, new in new_values.items():
        old = getattr(instance, field)
        if old != new:
            out[field] = [None if old in (None, "") else str(old), None if new in (None, "") else str(new)]
    return out


def record(category, action, summary, *, asset=None, person=None, details=None, at=None):
    actor = _actor.get()
    return HistoryEntry.objects.create(
        at=at or timezone.now(), actor=actor, actor_name=name_of(actor),
        category=category, action=action, summary=summary[:300],
        asset=asset, asset_tag=asset.tag if asset else "",
        person=person, person_name=name_of(person),
        details=details or {})
