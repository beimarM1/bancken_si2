from rest_framework.permissions import BasePermission


class IsSuperAdminConPassword(BasePermission):
    """
    Permiso estricto:
    1. El usuario debe estar autenticado y ser Superusuario (is_superuser=True).
    2. Debe enviar una 'contraseña maestra' en los Headers de la petición.
    """

    def has_permission(self, request, view):
        # 1. Verificar que sea el dueño del sistema
        if not bool(request.user and request.user.is_superuser):
            return False

        # 2. Leer la contraseña secreta que manda Angular en los headers
        # Postman/Angular deben mandar el header: X-Master-Password
        password_enviada = request.headers.get("X-Master-Password")

        # 3. Definir tu contraseña maestra (En producción, esto debería ir en el settings.py o .env)
        PASSWORD_MAESTRA = "12345678"

        # Si la contraseña coincide, le abrimos la puerta
        return password_enviada == PASSWORD_MAESTRA
