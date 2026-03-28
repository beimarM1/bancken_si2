from django.utils.deprecation import MiddlewareMixin
from .models import RegistroBitacora

class BitacoraMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        # Ignorar peticiones que no modifican datos (GET, OPTIONS, HEAD)
        method = request.method
        if method in ['GET', 'OPTIONS', 'HEAD']:
            return response
            
        # Solo registrar si la petición fue medianamente exitosa (200-399)
        if 200 <= response.status_code < 400:
            self._registrar_accion(request)
            
        return response

    def _registrar_accion(self, request):
        ip = self._get_client_ip(request)
        usuario = self._get_user(request)
        
        accion = self._determinar_accion(request)
        modulo = self._determinar_modulo(request)
        detalle = self._determinar_detalle(request, accion, modulo)

        if accion: # Si detectamos que es una acción válida a registrar
            try:
                RegistroBitacora.objects.create(
                    usuario=usuario,
                    accion=accion,
                    modulo=modulo,
                    detalle=detalle,
                    ip=ip
                )
            except Exception as e:
                # Evitar que la bitácora tire abajo la app si falla
                print(f"[Bitácora Middleware] Error al guardar registro: {e}")

    def _get_user(self, request):
        # Intentar autenticar por JWT (DRF) ya que el middleware clásico puede no tener el user listo
        try:
            from rest_framework_simplejwt.authentication import JWTAuthentication
            jwt_auth = JWTAuthentication()
            auth_result = jwt_auth.authenticate(request)
            if auth_result is not None:
                return auth_result[0] # Retorna (user, token)
        except Exception:
            pass
            
        # Fallback al request.user nativo
        return request.user if hasattr(request, 'user') and request.user.is_authenticated else None

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

    def _determinar_accion(self, request):
        method = request.method
        path = request.path.lower()
        
        # Identificando Login/Logout
        if 'login' in path or 'token/refresh' in path: 
            return 'LOGIN'
        elif 'logout' in path or 'blacklist' in path:
            return 'LOGOUT'
            
        # Identificando CRUD
        if method == 'POST':
            return 'CREAR'
        elif method in ['PUT', 'PATCH']:
            return 'EDITAR'
        elif method == 'DELETE':
            return 'ELIMINAR'
        
        return None

    def _determinar_modulo(self, request):
        # Ejemplo: /api/usuarios/ -> "Usuarios"
        path = request.path.strip('/') # quita / inicial y final
        partes = path.split('/')
        
        if len(partes) > 1 and partes[0] == 'api':
            return partes[1].capitalize()
        elif len(partes) > 0:
             return partes[0].capitalize()
        
        return "General"

    def _determinar_detalle(self, request, accion, modulo):
        if accion == 'LOGIN':
            return "Se ha iniciado sesión o refrescado el token en el sistema."
        elif accion == 'LOGOUT':
            return "Cierre de sesión."
        elif accion == 'CREAR':
            return f"Se creó un nuevo registro de {modulo}."
        elif accion == 'EDITAR':
            return f"Se actualizó un registro de {modulo}."
        elif accion == 'ELIMINAR':
            return f"Se eliminó un registro de {modulo}."
        
        return "Acción del usuario."
