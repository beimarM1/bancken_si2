from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RegistroClienteView, ClienteViewSet

router = DefaultRouter()
router.register(r'gestion', ClienteViewSet, basename='gestion_clientes')

urlpatterns = [
    # URL: http://127.0.0.1:8000/api/registro/
    path('registrar/', RegistroClienteView.as_view(), name='registro_cliente'),
    
    # 2. Rutas del CRUD para gestionar clientes (GET, POST, PUT, DELETE)
    # URL: http://127.0.0.1:8000/api/clientes/
    path('clientes/', include(router.urls)),
] 