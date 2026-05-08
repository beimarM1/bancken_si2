from .models import Tenant, set_current_tenant


class TenantMiddleware:
    """
    Detecta el tenant activo en cada request HTTP.

    Estrategia de detección (en orden de prioridad):
      1. Header X-Tenant-Slug (útil para desarrollo local y APIs)
      2. Subdominio de la URL (Ej: agencia-norte.seguria.com -> slug='agencia-norte')
      3. Sin tenant (Admin global / superusuario)

    Uso en settings.py (DEBE ir antes de BitacoraMiddleware):
        MIDDLEWARE = [
            ...
            "tenants.middleware.TenantMiddleware",
            "bitacoras.middleware.BitacoraMiddleware",
            ...
        ]
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tenant = self._resolver_tenant(request)

        # Inyectar en el hilo local Y en el request
        set_current_tenant(tenant)
        request.tenant = tenant

        response = self.get_response(request)

        # Limpiar siempre al terminar el request (evita fugas entre requests)
        set_current_tenant(None)
        return response

    def _resolver_tenant(self, request):
        """Intenta resolver el tenant por header primero, luego por subdominio."""

        # --- Prioridad 1: Header X-Tenant-Slug (dev local / Postman / apps móviles) ---
        slug_header = request.META.get('HTTP_X_TENANT_SLUG', '').strip()
        if slug_header:
            return self._buscar_tenant(slug=slug_header)

        # --- Prioridad 2: Subdominio ---
        host = request.get_host().split(':')[0]  # Quitar el puerto
        partes = host.split('.')
        # Ej: 'agencia-norte.seguria.com' -> partes = ['agencia-norte', 'seguria', 'com']
        if len(partes) >= 3:
            slug_subdominio = partes[0]
            # Evitar falsos positivos ('www', 'api', 'admin')
            if slug_subdominio not in ('www', 'api', 'admin', 'staging'):
                return self._buscar_tenant(slug=slug_subdominio)

        # --- Sin tenant (Admin global o entorno local sin subdominio) ---
        return None

    def _buscar_tenant(self, slug):
        """Busca el tenant en BD. Retorna None si no existe o está inactivo."""
        try:
            return Tenant.objects.get(slug=slug, activo=True)
        except Tenant.DoesNotExist:
            return None
