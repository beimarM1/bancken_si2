from rest_framework import viewsets
from django.contrib.auth import get_user_model
from .serializers import AgenteSerializer
from rest_framework.permissions import DjangoModelPermissions, IsAuthenticated

# Obtenemos nuestro modelo personalizado de Usuario
Usuario = get_user_model()

class AgenteViewSet(viewsets.ModelViewSet):
    serializer_class = AgenteSerializer
    permission_classes = [IsAuthenticated, DjangoModelPermissions]

    def get_queryset(self):
        """
        Filtramos el modelo Usuario para que este ViewSet solo muestre 
        a los que tienen el rol (grupo) de 'Agente'.
        """
        return Usuario.objects.filter(groups__name='Agente')