from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import RegistroBitacora
from .serializers import RegistroBitacoraSerializer
from rest_framework.permissions import DjangoModelPermissions

class RegistroBitacoraViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Vista protegida para ver los registros de la bitácora.
    Solo lectura para no permitir modificar el historial manualmente.
    """
    queryset = RegistroBitacora.objects.all()
    serializer_class = RegistroBitacoraSerializer
    permission_classes = [DjangoModelPermissions]


    
