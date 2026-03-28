from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AgenteViewSet

router = DefaultRouter()
router.register(r"agentes", AgenteViewSet, basename="gestion_agentes")

urlpatterns = [
    path("", include(router.urls)),
]
