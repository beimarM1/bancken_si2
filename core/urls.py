from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Al incluir 'usuarios.urls' bajo 'api/', Django crea automáticamente:
    # http://127.0.0.1:8000/api/login/ 
    # http://127.0.0.1:8000/api/logout/
    # http://127.0.0.1:8000/api/registro/
    # http://127.0.0.1:8000/api/roles/
    # http://127.0.0.1:8000/api/permisos/
    path('api/', include('usuarios.urls')),
    path('api/', include('bitacoras.urls')),
    path('api/', include('clientes.urls')),
    path('api/', include('tipo_de_seguro.urls')),
    path('api/', include('agentes.urls')),
    path('api/', include('administrador.urls')),
]