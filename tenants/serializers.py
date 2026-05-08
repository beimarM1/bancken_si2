from rest_framework import serializers
from django.utils import timezone
from .models import Tenant


class TenantSerializer(serializers.ModelSerializer):
    dias_restantes_prueba = serializers.SerializerMethodField()
    tiene_acceso_valido = serializers.SerializerMethodField()

    class Meta:
        model = Tenant
        fields = [
            "id",
            "nombre",
            "slug",
            "plan",
            "suscripcion_activa",
            "dias_prueba",
            "creado_en",
            "dias_restantes_prueba",
            "tiene_acceso_valido",
        ]

    def get_tiene_acceso_valido(self, obj):
        # Llama a la función que creamos en el modelo
        return obj.tiene_acceso()

    def get_dias_restantes_prueba(self, obj):
        if obj.suscripcion_activa:
            return 0  # Si ya pagó, no está en prueba

        from datetime import timedelta

        limite = obj.creado_en + timedelta(days=obj.dias_prueba)
        dias = (limite - timezone.now()).days
        return max(0, dias)  # Nunca devuelve números negativos
