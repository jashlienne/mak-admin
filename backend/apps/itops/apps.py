from django.apps import AppConfig


class ItopsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.itops"
    label = "itops"  # keeps existing tables and migrations
    verbose_name = "IT Operations"
