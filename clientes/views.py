from rest_framework import generics
from rest_framework.permissions import AllowAny
from django.contrib.auth import get_user_model
from .serializers import RegistroClienteSerializer, ClienteSerializer

from rest_framework import viewsets
from .models import Cliente

Usuario = get_user_model()


class RegistroClienteView(generics.CreateAPIView):
    """
    Ruta pública para el autoregistro de clientes.
    """

    queryset = Usuario.objects.all()
    permission_classes = [AllowAny]  # No pide token
    serializer_class = RegistroClienteSerializer


class ClienteViewSet(viewsets.ModelViewSet):
    """
    CRUD completo para gestionar Clientes desde el panel administrativo o por Agentes.
    """

    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer
    # permission_classes = [IsAuthenticated] # Descomenta esto cuando actives la seguridad
