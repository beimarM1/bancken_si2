from rest_framework import serializers
from .models import RegistroBitacora

class RegistroBitacoraSerializer(serializers.ModelSerializer):
    # Esto es para que el frontend reciba el email del usuario en lugar de solo su ID
    usuario_email = serializers.ReadOnlyField(source='usuario.email')

    class Meta:
        model = RegistroBitacora
        fields = ['id', 'usuario', 'usuario_email', 'accion', 'modulo', 'detalle', 'fecha', 'ip']