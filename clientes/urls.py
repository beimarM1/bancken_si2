"""from django.urls import path, include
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
] """
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RegistroClienteView, ClienteViewSet

# El router se encarga de las rutas automáticas del ViewSet (GET, POST, PUT, DELETE)
router = DefaultRouter()
# Usamos r'' para que la ruta sea directamente /api/clientes/
router.register(r'', ClienteViewSet, basename='gestion_clientes')

urlpatterns = [
    # URL: http://127.0.0.1:8000/api/registro/
    # Es la ruta pública para el CU1 / CU5 (Autoregistro)
    path('registrar/', RegistroClienteView.as_view(), name='registro_cliente'),
    
    # URL: http://127.0.0.1:8000/api/clientes/
    # Es la ruta para el CU5 (Gestión administrativa por Agentes/Admins)
    path('clientes/', include(router.urls)),
]