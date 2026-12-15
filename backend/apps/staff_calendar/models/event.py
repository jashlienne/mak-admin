from django.conf import settings
from django.db import models


class Event(models.Model):
    class Type(models.TextChoices):
        MEETING = "meeting", "Meeting"
        DEADLINE = "deadline", "Deadline"
        LEAVE = "leave", "Leave"
        OTHER = "other", "Other"

    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    event_type = models.CharField(max_length=20, choices=Type.choices, default=Type.MEETING)
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="calendar_events"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["starts_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gte=models.F("starts_at")),
                name="event_ends_after_start",
            )
        ]

    def __str__(self):
        return self.title

    def can_be_changed_by(self, user):
        return user.is_superuser or self.created_by_id == user.id
