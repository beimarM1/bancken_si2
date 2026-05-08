from rest_framework import viewsets
from .models import RegistroBitacora
from .serializers import RegistroBitacoraSerializer
from .permissions import IsSuperAdminConPassword

from rest_framework.permissions import IsAuthenticated
from tenants.mixins import TenantMixin


class RegistroBitacoraViewSet(viewsets.ReadOnlyModelViewSet):
    """
    VISTA DE MODO DIOS (Administrador General).
    Muestra TODOS los movimientos de TODAS las agencias.
    Requiere ser superusuario y enviar la contraseña maestra.
    """

    queryset = RegistroBitacora.objects.select_related("usuario", "tenant").all()
    serializer_class = RegistroBitacoraSerializer

    # Aplicamos nuestro candado de doble factor
    permission_classes = [IsSuperAdminConPassword]


# -----------------------------------------------------------
# VISTA 2: VISTA AGENCIA (Para tu cliente, el dueño de la agencia)
# -----------------------------------------------------------
class BitacoraAgenciaViewSet(TenantMixin, viewsets.ReadOnlyModelViewSet):
    """
    GET /api/bitacoras/mi-agencia/
    Muestra los movimientos SOLO de la agencia actual.
    """

    queryset = RegistroBitacora.objects.select_related("usuario").all()
    serializer_class = RegistroBitacoraSerializer
    permission_classes = [IsAuthenticated]  # Solo sesión normal

    def get_queryset(self):
        # 1. El Mixin aísla los datos para que solo vea su agencia
        qs = super().get_queryset()

        # 2. Regla: Solo el dueño de la agencia (staff) puede ver este historial
        if not self.request.user.is_staff:
            return qs.none()  # Si es un agente normal, le devolvemos una lista vacía

        return qs
