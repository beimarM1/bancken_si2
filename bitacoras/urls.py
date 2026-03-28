from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RegistroBitacoraViewSet

router = DefaultRouter()
router.register(r'bitacoras', RegistroBitacoraViewSet, basename='bitacora')

urlpatterns = [
    path('', include(router.urls)),
]
