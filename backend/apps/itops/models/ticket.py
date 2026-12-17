from django.conf import settings
from django.db import models
from django.utils import timezone

from ..exceptions import DomainError
from .asset import Asset


class Ticket(models.Model):
    class Category(models.TextChoices):
        HARDWARE = "hardware", "Hardware"
        SOFTWARE = "software", "Software"
        ACCESS = "access", "Access"
        OTHER = "other", "Other"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        RESOLVED = "resolved", "Resolved"

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 related_name="it_tickets")
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name="it_assigned_tickets")
    asset = models.ForeignKey(Asset, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="tickets")
    category = models.CharField(max_length=10, choices=Category.choices)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.OPEN)
    title = models.CharField(max_length=150)
    description = models.TextField()
    resolution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"#{self.pk} {self.title}"

    def claim(self, agent):
        if self.status == self.Status.RESOLVED:
            raise DomainError("This ticket is resolved. Reopen it first.")
        self.assignee, self.status = agent, self.Status.IN_PROGRESS

    def resolve(self, note=""):
        if self.status == self.Status.RESOLVED:
            raise DomainError("This ticket is already resolved.")
        self.status, self.resolution, self.resolved_at = self.Status.RESOLVED, note, timezone.now()

    def reopen(self):
        if self.status != self.Status.RESOLVED:
            raise DomainError("Only resolved tickets can be reopened.")
        self.status, self.resolved_at = self.Status.OPEN, None
