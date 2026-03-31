from rest_framework import viewsets
from django.contrib.auth import get_user_model
from .serializers import AdminSerializer
from rest_framework.permissions import IsAdminUser
from rest_framework.permissions import DjangoModelPermissions

Usuario = get_user_model()

class AdminViewSet(viewsets.ModelViewSet):
    serializer_class = AdminSerializer
    
    # Solo otros administradores deberían poder crear o gestionar administradores
    permission_classes = [DjangoModelPermissions]

    def get_queryset(self):
        return Usuario.objects.filter(groups__name='Administrador')