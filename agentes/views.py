from rest_framework import viewsets
from .models import Agente
from .serializers import AgenteSerializer


class AgenteViewSet(viewsets.ModelViewSet):
    """
    CRUD completo para Agentes.
    Permite crear Usuario + Asignar Rol + Crear Agente en un solo paso.
    """

    queryset = Agente.objects.all()
    serializer_class = AgenteSerializer
