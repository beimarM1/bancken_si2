from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TipoSeguroViewSet

router = DefaultRouter()
router.register(r'tipo-seguros', TipoSeguroViewSet, basename='tiposeguro')

urlpatterns = [
    path('', include(router.urls)),
]
