from django.contrib import admin

from .models import ActivityLog, Event


class ReadOnlyAdmin(admin.ModelAdmin):
    """Read only, so nothing can be changed without being logged."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Event)
class EventAdmin(ReadOnlyAdmin):
    list_display = ["title", "event_type", "starts_at", "ends_at", "created_by"]


@admin.register(ActivityLog)
class ActivityLogAdmin(ReadOnlyAdmin):
    list_display = ["created_at", "actor", "action", "event_title"]
