from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RegistroBitacoraViewSet, BitacoraAgenciaViewSet

router = DefaultRouter()
router.register(r"bitacoras", RegistroBitacoraViewSet, basename="bitacora")
router.register(r"mi-agencia", BitacoraAgenciaViewSet, basename="bitacora-agencia")
urlpatterns = [
    path("", include(router.urls)),
]
