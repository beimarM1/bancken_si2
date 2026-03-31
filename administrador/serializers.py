from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

Usuario = get_user_model()

class AdminSerializer(serializers.ModelSerializer):

    password = serializers.CharField(write_only=True, min_length=8, required=False)
    nombre_completo = serializers.ReadOnlyField(source="get_full_name")

    class Meta:
        model = Usuario
        fields = [
            "id", "username", "email", "password", "first_name", 
            "last_name", "nombre_completo", "ci", "telefono", 
            "is_staff", "is_active", "date_joined"
        ]

    def create(self, validated_data):
        # 1. Creamos el usuario con privilegios de staff
        # Los administradores del sistema siempre deben tener is_staff=True
        password = validated_data.pop('password', None)
        usuario = Usuario.objects.create_user(**validated_data)
        
        if password:
            usuario.set_password(password)
        
        usuario.is_staff = True # Permite acceso al sitio administrativo (CU7)
        usuario.save()

        # 2. Asignación al Grupo 'Administrador' (CU4)
        grupo_admin, _ = Group.objects.get_or_create(name="Administrador")
        usuario.groups.add(grupo_admin)

        return usuario