from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AdminViewSet

router = DefaultRouter()
router.register(r'administrador', AdminViewSet, basename='gestion_admin')

urlpatterns = [
    # URL: http://127.0.0.1:8000/api/admin/staff/
    path('', include(router.urls)),
]