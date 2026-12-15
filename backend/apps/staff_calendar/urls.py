from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import ActivityLogListView, CurrentUserView, EventViewSet

router = DefaultRouter()
router.register("events", EventViewSet, basename="event")

urlpatterns = [
    path("me/", CurrentUserView.as_view(), name="me"),
    path("logs/", ActivityLogListView.as_view(), name="logs"),
    *router.urls,
]
