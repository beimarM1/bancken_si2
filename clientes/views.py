from rest_framework import generics, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth import get_user_model
from .serializers import RegistroClienteSerializer, ClienteSerializer

Usuario = get_user_model()

class RegistroClienteView(generics.CreateAPIView):
    """
    CU1 / CU5: Ruta pública para el autoregistro de clientes.
    Utiliza el serializador de registro para procesar la contraseña y el rol.
    """
    queryset = Usuario.objects.all()
    permission_classes = [AllowAny]
    serializer_class = RegistroClienteSerializer


class ClienteViewSet(viewsets.ModelViewSet):
    """
    CU5: CRUD para gestionar Clientes (visto por Agentes o Admins).
    Filtra el modelo Usuario para mostrar solo a los que tienen el rol de Cliente.
    """
    serializer_class = ClienteSerializer
    # permission_classes = [IsAuthenticated] # Actívalo para proteger la ruta

    def get_queryset(self):
        # Filtramos para que solo devuelva usuarios que están en el grupo 'Cliente'
        # Esto asegura que un Agente no vea por error a un Administrador en esta lista.
        return Usuario.objects.filter(groups__name='Cliente')