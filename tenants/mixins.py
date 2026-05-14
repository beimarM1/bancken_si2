"""
tenants/mixins.py

Mixins reutilizables para aislar datos por Tenant en vistas DRF.
Importa y añade a cualquier APIView o ViewSet para protegerlo automáticamente.
"""

from rest_framework.exceptions import PermissionDenied


class TenantMixin:
    """
    Mixin base para TODAS las vistas de negocio.
    Garantiza tres cosas:
      1. Solo opera si hay un tenant activo en el request.
      2. Verifica que el tenant tenga una suscripción activa o esté en prueba gratis.
      3. Inyecta el tenant automáticamente al crear (perform_create).

    Uso:
        class MiVista(TenantMixin, generics.ListCreateAPIView):
            ...
    """

    def _get_tenant_or_403(self):
        # Si es superadmin y no manda tenant, lo dejamos pasar como "SUPERADMIN"
        if hasattr(self, 'request') and getattr(self.request, 'user', None) and self.request.user.is_superuser:
            tenant = getattr(self.request, "tenant", None)
            if tenant:
                return tenant
            return "SUPERADMIN"

        tenant = getattr(self.request, "tenant", None)

        # 1. Verificar que el tenant exista en el request
        if tenant is None:
            raise PermissionDenied(
                "Acceso denegado. Esta API requiere un contexto de agencia válido. "
                "En desarrollo, usa el header: X-Tenant-Slug: <slug>"
            )

        # 2. <-- LA MAGIA DEL PAYWALL: Verificar si tiene acceso o si ya venció -->
        if not tenant.tiene_acceso():
            raise PermissionDenied(
                "PAYWALL: Tu periodo de prueba o suscripción ha expirado. "
                "Por favor, actualiza tu plan para continuar usando SegurIA."
            )

        return tenant

    def get_queryset(self):
        """Filtra automáticamente el queryset por el tenant del request."""
        tenant = self._get_tenant_or_403()
        qs = super().get_queryset()
        
        if tenant == "SUPERADMIN":
            return qs

        # Re-aplicar el filtro de tenant por seguridad.
        # Esto soluciona el problema de los atributos 'queryset' estáticos en DRF
        # que se evalúan cuando el archivo es importado (sin contexto de request).
        return qs.filter(tenant=tenant)

    def perform_create(self, serializer):
        """Asigna el tenant automáticamente al crear cualquier objeto."""
        tenant = self._get_tenant_or_403()
        if tenant == "SUPERADMIN":
            serializer.save()
        else:
            serializer.save(tenant=tenant)


class TenantClienteMixin(TenantMixin):
    """
    Variante para el modelo Usuario (clientes/agentes).
    El Usuario usa FK directa a tenant en lugar de TenantModel.
    """

    def get_queryset(self):
        tenant = self._get_tenant_or_403()
        from django.contrib.auth import get_user_model

        Usuario = get_user_model()
        if tenant == "SUPERADMIN":
            return Usuario.objects.all()
            
        # Filtra manualmente porque Usuario no usa TenantManager
        return Usuario.objects.filter(tenant=tenant)

    def perform_create(self, serializer):
        tenant = self._get_tenant_or_403()
        if tenant == "SUPERADMIN":
            serializer.save()
        else:
            serializer.save(tenant=tenant)
