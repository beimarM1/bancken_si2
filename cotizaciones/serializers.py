from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Cotizacion
from planes_de_seguro.models import ClausulaAdicional
from planes_de_seguro.serializers import (
    PlanDeSeguroListSerializer,
    ClausulaAdicionalSerializer,
)

# Importación diferida para evitar circular imports
def get_expediente_serializer():
    from polizas_de_seguro.serializers import ExpedienteDocumentacionSerializer
    return ExpedienteDocumentacionSerializer

Usuario = get_user_model()


# ---------------------------------------------------------------------------
# Serializer para CALCULAR una cotización (POST /api/cotizaciones/calcular/)
# ---------------------------------------------------------------------------
class CalcularCotizacionSerializer(serializers.ModelSerializer):
    """
    Recibe todos los datos del formulario de cotización + cuestionario de salud.
    Valida las reglas de negocio del plan antes de procesar.
    """

    clausulas_adicionales = serializers.PrimaryKeyRelatedField(
        queryset=ClausulaAdicional.objects.filter(activa=True),
        many=True,
        required=False,
    )
    # Permite indicar el cliente cuando lo hace un agente/admin
    cliente_id = serializers.PrimaryKeyRelatedField(
        queryset=Usuario.objects.all(),
        source="cliente",
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Cotizacion
        fields = [
            "cliente_id",
            "plan",
            "clausulas_adicionales",
            "capital_asegurado",
            "plazo_anios",
            "frecuencia_pago",
            # Cuestionario de salud extendido
            "peso_kg",
            "altura_cm",
            "tiene_diabetes",
            "tiene_hipertension",
            "tiene_enfermedad_cardiaca",
            "tiene_cancer_historial",
            "tiene_enfermedad_respiratoria",
            "otras_enfermedades",
            "consume_alcohol_frecuente",
            "practica_deportes_riesgo",
            "notas",
        ]

    def validate(self, data):
        plan = data.get("plan")
        capital = data.get("capital_asegurado")
        plazo = data.get("plazo_anios")
        frecuencia = data.get("frecuencia_pago")

        if plan:
            # Validar capital dentro del rango del plan
            if capital and not (plan.capital_minimo <= capital <= plan.capital_maximo):
                raise serializers.ValidationError(
                    {
                        "capital_asegurado": (
                            f"El capital ${capital} está fuera del rango del plan "
                            f"(${plan.capital_minimo} – ${plan.capital_maximo})."
                        )
                    }
                )
            # Validar plazo
            if plazo and not (
                plan.plazo_minimo_anios <= plazo <= plan.plazo_maximo_anios
            ):
                raise serializers.ValidationError(
                    {
                        "plazo_anios": (
                            f"El plazo {plazo} años está fuera del rango del plan "
                            f"({plan.plazo_minimo_anios} – {plan.plazo_maximo_anios} años)."
                        )
                    }
                )
            # Validar frecuencia de pago
            if frecuencia and frecuencia not in plan.get_frecuencias_list():
                raise serializers.ValidationError(
                    {
                        "frecuencia_pago": (
                            f"La frecuencia '{frecuencia}' no está permitida por este plan. "
                            f"Opciones: {plan.get_frecuencias_list()}"
                        )
                    }
                )
        return data


# ---------------------------------------------------------------------------
# Serializer de respuesta / detalle
# ---------------------------------------------------------------------------
class CotizacionSerializer(serializers.ModelSerializer):
    plan_detalle = PlanDeSeguroListSerializer(source="plan", read_only=True)
    clausulas_detalle = ClausulaAdicionalSerializer(
        source="clausulas_adicionales", many=True, read_only=True
    )
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    nivel_riesgo_display = serializers.CharField(
        source="get_nivel_riesgo_display", read_only=True
    )
    frecuencia_pago_display = serializers.CharField(
        source="get_frecuencia_pago_display", read_only=True
    )
    cliente_nombre = serializers.CharField(
        source="cliente.get_full_name", read_only=True
    )
    cliente_email = serializers.CharField(source="cliente.email", read_only=True)
    expediente = serializers.SerializerMethodField()

    def get_expediente(self, obj):
        """Incluye el expediente KYC anidado si existe."""
        try:
            exp = obj.expediente
            return {
                "id": exp.id,
                "validado_por_analista": exp.validado_por_analista,
                "observaciones_analista": exp.observaciones_analista,
                "ci_anverso_url": exp.ci_anverso_url,
                "ci_reverso_url": exp.ci_reverso_url,
                "domicilio_url": exp.domicilio_url,
            }
        except Exception:
            return None

    class Meta:
        model = Cotizacion
        fields = [
            "id",
            "cliente_nombre",
            "cliente_email",
            "plan_detalle",
            "clausulas_detalle",
            "capital_asegurado",
            "plazo_anios",
            "frecuencia_pago",
            "frecuencia_pago_display",
            # Cuestionario de salud
            "peso_kg",
            "altura_cm",
            "tiene_diabetes",
            "tiene_hipertension",
            "tiene_enfermedad_cardiaca",
            "tiene_cancer_historial",
            "tiene_enfermedad_respiratoria",
            "otras_enfermedades",
            "consume_alcohol_frecuente",
            "practica_deportes_riesgo",
            # Resultados actuariales
            "prima_base_anual",
            "prima_ajustada_anual",
            "prima_por_frecuencia",
            "recargo_medico_aplicado",
            # Resultados IA
            "score_riesgo",
            "nivel_riesgo",
            "nivel_riesgo_display",
            "detalle_riesgo",
            # Estado
            "estado",
            "estado_display",
            "fecha_creacion",
            "fecha_expiracion",
            "notas",
            # Expediente KYC anidado
            "expediente",
        ]
        read_only_fields = [
            "prima_base_anual",
            "prima_ajustada_anual",
            "prima_por_frecuencia",
            "recargo_medico_aplicado",  # El cliente no puede modificar su propio recargo
            "score_riesgo",
            "nivel_riesgo",
            "detalle_riesgo",
            "estado",
            "fecha_creacion",
            "fecha_expiracion",
        ]
