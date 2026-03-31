from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import TipoSeguro
from .serializers import TipoSeguroSerializer
from rest_framework.permissions import DjangoModelPermissions

class TipoSeguroViewSet(viewsets.ModelViewSet):
    """
    CRUD para Tipo de Seguro
    Permite crear, leer, actualizar y eliminar tipos de seguros.
    """
    queryset = TipoSeguro.objects.all()
    serializer_class = TipoSeguroSerializer
    filterset_fields = ['estado'] # Si se requiriese filtrar por estado u otros
    search_fields = ['nombre', 'codigo_interno']
    permission_classes = [DjangoModelPermissions] # Si la API requiere estar autenticado
