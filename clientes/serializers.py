from rest_framework import serializers
from django.contrib.auth.models import Group
from django.contrib.auth.hashers import make_password
from django.contrib.auth import get_user_model
from .models import Cliente

Usuario = get_user_model()


class RegistroClienteSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, min_length=8)

    class Meta:
        model = Usuario
        # Pedimos los datos básicos del usuario
        fields = [
            "email",
            "username",
            "password",
            "first_name",
            "last_name",
            "ci",
            "telefono",
            "direccion",
        ]

    def create(self, validated_data):
        # 1. Encriptamos la contraseña
        validated_data["password"] = make_password(validated_data.get("password"))

        # 2. Creamos al Usuario en la tabla principal
        usuario = super().create(validated_data)

        # 3. Le asignamos el rol "Cliente" automáticamente
        grupo_cliente, creado = Group.objects.get_or_create(name="Cliente")
        usuario.groups.add(grupo_cliente)

        # 4. Le creamos su perfil en la tabla Cliente (de esta nueva app)
        Cliente.objects.create(usuario=usuario)

        return usuario


class ClienteSerializer(serializers.ModelSerializer):
    # Esto es opcional, pero ayuda a que al hacer un GET de cliente,
    # te traiga también el nombre, apellido y correo del usuario vinculado
    nombre_completo = serializers.CharField(
        source="usuario.get_full_name", read_only=True
    )
    email = serializers.EmailField(source="usuario.email", read_only=True)
    ci = serializers.CharField(source="usuario.ci", read_only=True)

    class Meta:
        model = Cliente
        fields = [
            "id",
            "usuario",
            "nombre_completo",
            "email",
            "ci",
            "fecha_nacimiento",
            "activo",
        ]
