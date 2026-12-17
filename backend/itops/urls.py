from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("assets", views.AssetViewSet, basename="it-asset")
router.register("allocations", views.AllocationViewSet, basename="it-allocation")
router.register("incidents", views.IncidentViewSet, basename="it-incident")
router.register("tickets", views.TicketViewSet, basename="it-ticket")
router.register("offboardings", views.OffboardingViewSet, basename="it-offboarding")
router.register("history", views.HistoryViewSet, basename="it-history")
router.register("people", views.PeopleViewSet, basename="it-person")

urlpatterns = [
    path("dashboard/", views.DashboardView.as_view()),
    path("", include(router.urls)),
]
