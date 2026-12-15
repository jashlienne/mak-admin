from django.contrib import admin

from .models import Allocation, Asset, Incident, Ticket


class ReadOnlyAdmin(admin.ModelAdmin):
    """History is written by the desk workflows, so it can't be hand-edited here."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("tag", "name", "type", "status", "assigned_to", "issued_on")
    list_filter = ("type", "status")
    search_fields = ("tag", "name", "serial_number", "assigned_to__username")
    readonly_fields = ("status", "assigned_to", "issued_on")  # moved via the dashboard


@admin.register(Allocation)
class AllocationAdmin(ReadOnlyAdmin):
    list_display = ("asset", "user", "issued_on", "returned_on", "return_reason")
    search_fields = ("asset__tag", "user__username")


@admin.register(Incident)
class IncidentAdmin(ReadOnlyAdmin):
    list_display = ("asset", "holder", "broken_on", "resolved_on", "outcome")
    list_filter = ("outcome",)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "reporter", "assignee", "category", "priority", "status")
    list_filter = ("status", "category", "priority")
