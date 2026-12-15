from django.db import transaction

from ..models import ActivityLog, Event


class EventService:
    """The only place events are written, so every change gets a log entry."""

    def __init__(self, actor):
        self.actor = actor

    @transaction.atomic
    def create(self, data):
        event = Event.objects.create(created_by=self.actor, **data)
        self._record(ActivityLog.Action.CREATED, event)
        return event

    @transaction.atomic
    def update(self, event, data):
        changed = [name for name, value in data.items() if getattr(event, name) != value]
        if not changed:
            return event
        for name in changed:
            setattr(event, name, data[name])
        event.save()
        self._record(ActivityLog.Action.UPDATED, event, changed)
        return event

    @transaction.atomic
    def delete(self, event):
        self._record(ActivityLog.Action.DELETED, event)
        event.delete()

    def _record(self, action, event, changed_fields=None):
        ActivityLog.objects.create(
            action=action,
            actor=self.actor,
            event_id_ref=event.pk,
            event_title=event.title,
            changed_fields=changed_fields or [],
        )
