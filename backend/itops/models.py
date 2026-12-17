"""Entities. Each one protects its own rules; multi-step workflows live in services.py."""
from datetime import date

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from .exceptions import DomainError, InvalidTransition


class Asset(models.Model):
    class Type(models.TextChoices):
        LAPTOP = "laptop", "Laptop"
        DESKTOP = "desktop", "Desktop"
        MONITOR = "monitor", "Monitor"
        PHONE = "phone", "Phone"
        CHARGER = "charger", "Charger"
        ACCESS_CARD = "access_card", "Access card"
        PERIPHERAL = "peripheral", "Peripheral"
        SOFTWARE = "software", "Software licence"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        IN_STOCK = "in_stock", "In stock"
        ASSIGNED = "assigned", "Assigned"
        BROKEN = "broken", "Broken"
        REPAIR = "repair", "In repair"
        RETIRED = "retired", "Retired"

    class RetireReason(models.TextChoices):
        SOLD = "sold", "Sold"
        DONATED = "donated", "Donated"
        RECYCLED = "recycled", "Recycled / e-waste"
        LOST = "lost", "Lost"
        STOLEN = "stolen", "Stolen"
        OBSOLETE = "obsolete", "Obsolete"
        WRITTEN_OFF = "written_off", "Written off (broken)"
        REPLACED = "replaced", "Replaced"
        OTHER = "other", "Other"

    # The only moves an asset may make. Retired is final.
    TRANSITIONS = {
        "in_stock": {"assigned", "broken", "retired"},
        "assigned": {"in_stock", "broken"},          # in_stock = handed back
        "broken": {"repair", "assigned", "in_stock", "retired"},
        "repair": {"broken", "assigned", "in_stock", "retired"},
        "retired": set(),
    }

    tag = models.CharField(max_length=30, unique=True)  # e.g. LAPT-26H69G3
    name = models.CharField(max_length=120)
    type = models.CharField(max_length=20, choices=Type.choices)
    serial_number = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_STOCK)
    # Current holder. Only AllocationService changes this; history lives in Allocation.
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="it_assets",
    )
    issued_on = models.DateField(null=True, blank=True)
    purchased_on = models.DateField(null=True, blank=True)
    warranty_until = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    # Filled in when the asset leaves the fleet (see AssetDesk.retire).
    retired_on = models.DateField(null=True, blank=True)
    retired_reason = models.CharField(max_length=20, choices=RetireReason.choices, blank=True)

    class Meta:
        ordering = ["tag"]

    def __str__(self):
        return f"{self.tag} - {self.name}"

    @property
    def is_held(self):
        return self.assigned_to_id is not None

    def move_to(self, status):
        if status == self.status:
            return
        if status not in self.TRANSITIONS[self.status]:
            raise InvalidTransition(
                f"{self.tag} can't go from {self.get_status_display()} "
                f"to {self.Status(status).label}.")
        self.status = status

    def settled_status(self):
        """Where a working asset belongs: with its holder, or back in stock."""
        return self.Status.ASSIGNED if self.is_held else self.Status.IN_STOCK


class Allocation(models.Model):
    """One loan of an asset to a person, from issue to return."""

    class IssueReason(models.TextChoices):
        NEW_HIRE = "new_hire", "New hire"
        REPLACEMENT = "replacement", "Replacement"
        TRANSFER = "transfer", "Transfer"
        OTHER = "other", "Other"

    class ReturnReason(models.TextChoices):
        OFFBOARDING = "offboarding", "Offboarding"
        REPLACED = "replaced", "Replaced"
        TRANSFER = "transfer", "Transfer"
        OTHER = "other", "Other"

    class Condition(models.TextChoices):
        GOOD = "good", "Good"
        DAMAGED = "damaged", "Damaged"

    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="allocations")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             related_name="it_allocations")
    issued_on = models.DateField()
    returned_on = models.DateField(null=True, blank=True)
    issue_reason = models.CharField(max_length=20, choices=IssueReason.choices,
                                    default=IssueReason.NEW_HIRE)
    return_reason = models.CharField(max_length=20, choices=ReturnReason.choices, blank=True)
    return_condition = models.CharField(max_length=10, choices=Condition.choices, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-issued_on", "-id"]
        constraints = [models.UniqueConstraint(
            fields=["asset"], condition=Q(returned_on__isnull=True),
            name="one_open_allocation_per_asset")]

    @property
    def is_open(self):
        return self.returned_on is None

    def close(self, on, reason, condition):
        if not self.is_open:
            raise DomainError("This allocation is already closed.")
        if on < self.issued_on:
            raise DomainError("Return date can't be before the issue date.")
        self.returned_on, self.return_reason, self.return_condition = on, reason, condition


class Incident(models.Model):
    """A breakage. holder = who had the asset when it broke."""

    class Outcome(models.TextChoices):
        REPAIRED = "repaired", "Repaired"
        REPLACED = "replaced", "Replaced"
        WRITTEN_OFF = "written_off", "Written off"

    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="incidents")
    holder = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                               on_delete=models.SET_NULL, related_name="it_incidents")
    broken_on = models.DateField()
    reason = models.TextField()
    resolved_on = models.DateField(null=True, blank=True)
    outcome = models.CharField(max_length=15, choices=Outcome.choices, blank=True)
    resolution = models.TextField(blank=True)
    replaced_by = models.ForeignKey(Asset, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="replaces")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-broken_on", "-id"]

    def __str__(self):
        return f"{self.asset.tag} broke on {self.broken_on}"

    @property
    def is_open(self):
        return self.resolved_on is None

    def close(self, on, outcome, note="", replaced_by=None):
        if not self.is_open:
            raise DomainError("This breakage is already closed.")
        if on < self.broken_on:
            raise DomainError("Resolved date can't be before the date it broke.")
        self.resolved_on, self.outcome, self.resolution = on, outcome, note
        self.replaced_by = replaced_by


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


class Offboarding(models.Model):
    """Why and when a person left. Written when IT offboards them; can be corrected later."""

    class Reason(models.TextChoices):
        RESIGNED = "resigned", "Resigned"
        CONTRACT_ENDED = "contract_ended", "Contract ended"
        INTERNSHIP_ENDED = "internship_ended", "Internship ended"
        TERMINATED = "terminated", "Terminated"
        OTHER = "other", "Other"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             related_name="it_offboardings")
    reason = models.CharField(max_length=20, choices=Reason.choices, default=Reason.OTHER)
    last_day = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_day", "-id"]


class HistoryEntry(models.Model):
    """Append-only audit trail: who did what, when. Written by audit.record(), never edited.

    Names and tags are copied in so an entry still reads correctly after the
    asset or person is deleted.
    """

    class Category(models.TextChoices):
        ASSET = "asset", "Assets"
        LOAN = "loan", "Issue / return"
        BREAKAGE = "breakage", "Breakages"
        PERSON = "person", "People"
        TICKET = "ticket", "Tickets"

    at = models.DateTimeField(default=timezone.now, db_index=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.SET_NULL, related_name="+")
    actor_name = models.CharField(max_length=150, blank=True)
    category = models.CharField(max_length=10, choices=Category.choices)
    action = models.CharField(max_length=30)
    summary = models.CharField(max_length=300)
    asset = models.ForeignKey(Asset, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="history")
    asset_tag = models.CharField(max_length=30, blank=True)
    person = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                               on_delete=models.SET_NULL, related_name="it_history")
    person_name = models.CharField(max_length=150, blank=True)
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-at", "-id"]
        verbose_name_plural = "history entries"

    def __str__(self):
        return f"{self.at:%Y-%m-%d %H:%M} {self.summary}"
