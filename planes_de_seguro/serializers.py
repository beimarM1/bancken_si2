from rest_framework import serializers
from .models import PlanDeSeguro, ClausulaAdicional


class ClausulaAdicionalSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)

    class Meta:
        model = ClausulaAdicional
        fields = [
            "id", "nombre", "tipo", "tipo_display", "descripcion",
            "sobrecargo_porcentaje", "activa",
        ]


# Serializer ligero para listas / cotizaciones
class PlanDeSeguroListSerializer(serializers.ModelSerializer):
    tipo_plan_display  = serializers.CharField(source="get_tipo_plan_display", read_only=True)
    tipo_seguro_nombre = serializers.CharField(source="tipo_seguro.nombre", read_only=True)

    class Meta:
        model = PlanDeSeguro
        fields = [
            "id", "nombre", "tipo_plan", "tipo_plan_display",
            "tipo_seguro_nombre", "capital_minimo", "capital_maximo",
            "plazo_minimo_anios", "plazo_maximo_anios",
            "tasa_base", "frecuencias_permitidas",
            "edad_minima", "edad_maxima", "estado",
        ]


# Serializer completo para creación / detalle
class PlanDeSeguroSerializer(serializers.ModelSerializer):
    tipo_plan_display   = serializers.CharField(source="get_tipo_plan_display", read_only=True)
    tipo_seguro_nombre  = serializers.CharField(source="tipo_seguro.nombre", read_only=True)
    clausulas_disponibles = ClausulaAdicionalSerializer(many=True, read_only=True)

    class Meta:
        model = PlanDeSeguro
        fields = [
            "id", "nombre", "tipo_plan", "tipo_plan_display",
            "tipo_seguro", "tipo_seguro_nombre", "descripcion",
            "capital_minimo", "capital_maximo",
            "plazo_minimo_anios", "plazo_maximo_anios",
            "tasa_base", "frecuencias_permitidas",
            "edad_minima", "edad_maxima",
            "umbral_examen_medico",
            "clausulas_disponibles",
            "estado", "creado_en", "actualizado_en",
        ]
        read_only_fields = ["creado_en", "actualizado_en"]
