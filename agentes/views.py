from rest_framework import viewsets
from django.contrib.auth import get_user_model
from .serializers import AgenteSerializer
from rest_framework.permissions import DjangoModelPermissions, IsAuthenticated
from tenants.mixins import TenantClienteMixin

# Obtenemos nuestro modelo personalizado de Usuario
Usuario = get_user_model()


class AgenteViewSet(TenantClienteMixin, viewsets.ModelViewSet):
    queryset = Usuario.objects.all()
    serializer_class = AgenteSerializer
    permission_classes = [IsAuthenticated, DjangoModelPermissions]

    def get_queryset(self):
        """
        Filtra primero por tenant y luego por grupo 'Agente'.
        """
        qs = super().get_queryset()
        return qs.filter(groups__name="Agente")
