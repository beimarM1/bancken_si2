from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenRefreshView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
urlpatterns = [
    path('admin/', admin.site.urls),

    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # CU1, CU2, CU3, CU4, CU6 — Usuarios, autenticación y roles
    path('api/', include('usuarios.urls')),
    # CU7 — Bitácora de auditoría
    path('api/', include('bitacoras.urls')),
    # CU5 — Gestión de clientes
    path('api/', include('clientes.urls')),
    # Base de tipos de seguro
    path('api/', include('tipo_de_seguro.urls')),
    # CU9 — Gestión de agentes
    path('api/', include('agentes.urls')),
    # Módulo administrativo
    path('api/', include('administrador.urls')),
    # CU8 — Planes de seguro y cláusulas adicionales
    path('api/', include('planes_de_seguro.urls')),
    # CU10, CU13 — Cotizaciones y motor actuarial + IA de riesgo
    path('api/', include('cotizaciones.urls')),
    # CU11, CU12 — Órdenes médicas y resultados
    path('api/', include('ordenes_medicas.urls')),
    # Pólizas de Seguro
    path('api/', include('polizas_de_seguro.urls')),
    # --- Multi-Tenant SaaS: Registro de agencias ---
    path('api/tenants/', include('tenants.urls')),
    # Reportes Dinámicos Omnicanal
    path('api/reportes/', include('reportes.urls')),
    # CU-Backup/Restore: Copias de seguridad y restauración
    path('api/', include('backups.urls')),

    # Notificaciones
    path('api/', include('notificaciones.urls')),
    
    # Documentación de la API
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]

# Servir archivos media en modo desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
