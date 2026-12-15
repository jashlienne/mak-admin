from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AssetViewSet, OverviewView, TicketViewSet

router = DefaultRouter()
router.register("assets", AssetViewSet, basename="it-asset")
router.register("tickets", TicketViewSet, basename="it-ticket")

urlpatterns = [
    path("overview/", OverviewView.as_view()),
    path("", include(router.urls)),
]
