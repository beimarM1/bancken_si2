from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

Usuario = get_user_model()


# 1. SERIALIZADOR DE REGISTRO (Para POST /crear-cliente/)
class RegistroClienteSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, min_length=8)

    class Meta:
        model = Usuario
        fields = [
            "email",
            "username",
            "password",
            "first_name",
            "last_name",
            "ci",
            "telefono",
            "direccion",
            "fecha_nacimiento",
            "genero",
            "profesion_oficio",
            "es_fumador",
            "ingresos_mensuales",
        ]

    def create(self, validated_data):
        # Cifrado automático y creación
        usuario = Usuario.objects.create_user(**validated_data)

        # Asignación de Rol (CU4)
        grupo_cliente, _ = Group.objects.get_or_create(name="Cliente")
        usuario.groups.add(grupo_cliente)
        return usuario


# 2. SERIALIZADOR DE GESTIÓN (Para GET, PUT, PATCH /clientes/)
class ClienteSerializer(serializers.ModelSerializer):
    # Campos de solo lectura para mostrar en la interfaz (CU5)
    nombre_completo = serializers.ReadOnlyField(source="get_full_name")

    class Meta:
        model = Usuario
        fields = [
            "id",
            "nombre_completo",
            "email",
            "username",
            "ci",
            "telefono",
            "direccion",
            "fecha_nacimiento",
            "genero",
            "profesion_oficio",
            "es_fumador",
            "ingresos_mensuales",
            "is_active",  # Para saber si el cliente está habilitado
        ]
        # Hacemos que campos sensibles de identidad no se puedan cambiar masivamente
        read_only_fields = ["email", "username", "ci"]
