from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.hashers import make_password
from .models import Agente

Usuario = get_user_model()


class AgenteSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(write_only=True)
    last_name = serializers.CharField(write_only=True)
    ci = serializers.CharField(write_only=True)

    # 2. Campo para que TÚ elijas el rol dinámicamente
    rol = serializers.CharField(write_only=True)

    # 3. Campos de solo lectura para ver quién es el agente cuando hagamos un GET
    nombre_completo = serializers.CharField(
        source="usuario.get_full_name", read_only=True
    )
    correo = serializers.EmailField(source="usuario.email", read_only=True)

    class Meta:
        model = Agente
        fields = [
            # Campos para mandar en el POST
            "username",
            "email",
            "password",
            "first_name",
            "last_name",
            "ci",
            "rol",
            "codigo_licencia",
            "fecha_ingreso",
            "nivel",
            "comision_base_porcentaje",
            "sucursal",
            "estado_activo",
            # Campos de lectura
            "id",
            "usuario",
            "nombre_completo",
            "correo",
        ]
        extra_kwargs = {"usuario": {"read_only": True}}  # Django lo llenará solo

    def create(self, validated_data):
        # Sacamos los datos que pertenecen a la tabla Usuario y al Rol
        username = validated_data.pop("username")
        email = validated_data.pop("email")
        password = validated_data.pop("password")
        first_name = validated_data.pop("first_name")
        last_name = validated_data.pop("last_name")
        ci = validated_data.pop("ci")
        rol_nombre = validated_data.pop("rol")

        # PASO A: Creamos el Usuario
        usuario = Usuario.objects.create(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            ci=ci,
            password=make_password(password),
        )

        # PASO B: Le asignamos el rol que enviaste desde Postman
        try:
            grupo = Group.objects.get(name=rol_nombre)
            usuario.groups.add(grupo)
        except Group.DoesNotExist:
            # Si escribes mal el rol, borramos al usuario para no dejar datos basura y avisamos
            usuario.delete()
            raise serializers.ValidationError(
                {"rol": f"El rol '{rol_nombre}' no existe."}
            )

        # PASO C: Creamos el perfil de Agente con los datos que sobraron en validated_data
        agente = Agente.objects.create(usuario=usuario, **validated_data)

        return agente
