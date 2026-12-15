from django.conf import settings
from django.db import models


class ActivityLog(models.Model):
    """History of changes. The event id is a plain number so logs outlive deleted events."""

    class Action(models.TextChoices):
        CREATED = "created", "Created"
        UPDATED = "updated", "Updated"
        DELETED = "deleted", "Deleted"

    action = models.CharField(max_length=10, choices=Action.choices)
    event_id_ref = models.BigIntegerField()
    event_title = models.CharField(max_length=120)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    changed_fields = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.actor} {self.action} {self.event_title}"
