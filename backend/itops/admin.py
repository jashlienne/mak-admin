from django.contrib import admin

from .models import Asset, Ticket


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("tag", "name", "type", "status", "assigned_to", "warranty_until")
    list_filter = ("type", "status")
    search_fields = ("tag", "name", "serial_number", "assigned_to__username")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "reporter", "category", "priority", "status", "created_at")
    list_filter = ("status", "category", "priority")
    search_fields = ("title", "reporter__username", "asset__tag")
