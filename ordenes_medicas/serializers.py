from rest_framework import serializers
from .models import OrdenMedica, ResultadoMedico, DictamenMedico


class ResultadoMedicoSerializer(serializers.ModelSerializer):
    cargado_por_nombre  = serializers.CharField(source="cargado_por.get_full_name", read_only=True)

    class Meta:
        model = ResultadoMedico
        fields = [
            "id", "orden", "tipo_examen", "resultado",
            "archivo", "es_normal", "fecha_examen",
            "fecha_carga", "cargado_por", "cargado_por_nombre",
        ]
        read_only_fields = ["orden", "cargado_por", "fecha_carga"]


class DictamenMedicoSerializer(serializers.ModelSerializer):
    conclusion_display  = serializers.CharField(source="get_conclusion_display", read_only=True)
    medico_nombre       = serializers.CharField(source="medico.get_full_name", read_only=True)

    class Meta:
        model = DictamenMedico
        fields = [
            "id", "orden", "medico", "medico_nombre",
            "conclusion", "conclusion_display",
            "impacto_prima_pct", "observaciones", "fecha_dictamen",
        ]
        read_only_fields = ["orden", "medico", "fecha_dictamen"]


class OrdenMedicaSerializer(serializers.ModelSerializer):
    estado_display      = serializers.CharField(source="get_estado_display", read_only=True)
    cliente_nombre      = serializers.CharField(source="cliente.get_full_name", read_only=True)
    cliente_email       = serializers.CharField(source="cliente.email", read_only=True)
    resultados          = ResultadoMedicoSerializer(many=True, read_only=True)
    dictamen            = DictamenMedicoSerializer(read_only=True)
    total_resultados    = serializers.SerializerMethodField()

    class Meta:
        model = OrdenMedica
        fields = [
            "id", "cotizacion", "cliente", "cliente_nombre", "cliente_email",
            "examenes_requeridos", "estado", "estado_display",
            "fecha_generacion", "fecha_limite", "notas_adicionales",
            "resultados", "dictamen", "total_resultados",
        ]
        read_only_fields = [
            "cotizacion", "cliente", "examenes_requeridos",
            "fecha_generacion", "estado",
        ]

    def get_total_resultados(self, obj):
        return obj.resultados.count()


class OrdenMedicaListSerializer(serializers.ModelSerializer):
    """Serializer ligero para listados."""
    estado_display   = serializers.CharField(source="get_estado_display", read_only=True)
    cliente_nombre   = serializers.CharField(source="cliente.get_full_name", read_only=True)
    cliente_email    = serializers.CharField(source="cliente.email", read_only=True)
    total_examenes   = serializers.SerializerMethodField()
    total_resultados = serializers.SerializerMethodField()

    class Meta:
        model = OrdenMedica
        fields = [
            "id", "cotizacion", "cliente", "cliente_nombre", "cliente_email",
            "estado", "estado_display", "fecha_generacion",
            "fecha_limite", "total_examenes", "total_resultados",
        ]

    def get_total_examenes(self, obj):
        return len(obj.examenes_requeridos) if obj.examenes_requeridos else 0

    def get_total_resultados(self, obj):
        return obj.resultados.count()
