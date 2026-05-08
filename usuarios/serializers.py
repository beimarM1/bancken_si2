from rest_framework import serializers
from django.contrib.auth.models import Group, Permission
from django.contrib.auth.hashers import make_password
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Usuario  # Asegúrate de importar tu modelo Usuario


# 1. Serializador para listar los permisos
class PermisoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "name", "codename"]


# 2. Serializador para el CRUD de Roles (Grupos)
class RolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ["id", "name", "permissions"]


# 3. Serializador Personalizado para el Login (Devuelve tokens + datos)
class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)

        data["usuario"] = {
            "id": self.user.id,
            "email": self.user.email,
            "nombre": f"{self.user.first_name} {self.user.last_name}".strip(),
            "ci": self.user.ci,
            "tenant_slug": self.user.tenant.slug if self.user.tenant else None,
            "tenant_nombre": self.user.tenant.nombre
            if self.user.tenant
            else "Admin Global",
        }

        grupos = self.user.groups.all()
        if grupos.exists():
            data["usuario"]["rol"] = grupos[0].name
        else:
            data["usuario"]["rol"] = "Sin rol"

        return data


# 4. Serializador para Registrar Usuarios (Encripta la contraseña)
class RegistroSerializer(serializers.ModelSerializer):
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
        ]

    def create(self, validated_data):
        request = self.context.get("request")
        tenant = getattr(request, "tenant", None)
        validated_data["password"] = make_password(validated_data.get("password"))
        user = Usuario.objects.create(tenant=tenant, **validated_data)
        return super(RegistroSerializer, self).create(validated_data)


"""
# No olvides importar tu modelo si no lo has hecho en esta sección
class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        # Puedes agregar los campos que necesites listar/editar (agentes, riesgo, etc.)
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "ci",
            "telefono",
            "direccion",
            "tipo_documento",
            "genero",
            "is_active",
            "groups",
        ]
        # Si quisieras permitir cambiar contraseña desde aquí, asegúrate de ocultarla:
        extra_kwargs = {"password": {"write_only": True}}
"""


class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "ci",
            "telefono",
            "direccion",
            "tipo_documento",
            "genero",
            "is_active",
            "groups",
        ]
        extra_kwargs = {"password": {"write_only": True}}

    def to_representation(self, instance):
        # 1. Obtenemos la respuesta original (que trae los groups como lista de IDs)
        response = super().to_representation(instance)

        # 2. Reemplazamos esa lista de IDs por una lista de objetos con el ID y el Nombre del rol
        response["groups"] = [
            {"id": group.id, "name": group.name} for group in instance.groups.all()
        ]

        return response
