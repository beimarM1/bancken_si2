from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

Usuario = get_user_model()

class AgenteSerializer(serializers.ModelSerializer):
    # Campos obligatorios para el registro inicial
    password = serializers.CharField(write_only=True, min_length=8)
    nombre_completo = serializers.ReadOnlyField(source="get_full_name")

    class Meta:
        model = Usuario
        fields = [
            "id", "username", "email", "password", "first_name", "last_name",
            "nombre_completo", "ci", "telefono", "codigo_licencia", 
            "fecha_ingreso", "nivel", "comision_base_porcentaje", "sucursal", "is_active"
        ]

    def create(self, validated_data):
        # 1. Creamos el usuario con el método correcto para cifrar password
        usuario = Usuario.objects.create_user(**validated_data)

        # 2. Asignación automática del Rol "Agente" (CU4)
        grupo_agente, _ = Group.objects.get_or_create(name="Agente")
        usuario.groups.add(grupo_agente)

        return usuario