from rest_framework import generics, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth import get_user_model
from .serializers import RegistroClienteSerializer, ClienteSerializer
from tenants.mixins import TenantClienteMixin  # Multi-Tenant SaaS

Usuario = get_user_model()


class RegistroClienteView(TenantClienteMixin, generics.CreateAPIView):
    """
    CU1 / CU5: Ruta pública para el autoregistro de clientes.
    Utiliza el serializador de registro para procesar la contraseña y el rol.
    """

    queryset = Usuario.objects.all()
    permission_classes = [AllowAny]
    serializer_class = RegistroClienteSerializer


class ClienteViewSet(TenantClienteMixin, viewsets.ModelViewSet):
    """
    CU5: CRUD para gestionar Clientes (visto por Agentes o Admins).
    Filtra el modelo Usuario para mostrar solo a los que tienen el rol de Cliente.
    """

    # <-- AGRÉGALE ESTA LÍNEA por seguridad de DRF -->
    queryset = Usuario.objects.all()

    serializer_class = ClienteSerializer
    permission_classes = [IsAuthenticated]  # ¡Ya puedes activarlo sin miedo!

    def get_queryset(self):
        # Primero filtra por el tenant activo (aislamiento)
        qs = super().get_queryset()
        # Luego filtra por el rol Cliente
        return qs.filter(groups__name="Cliente")
