from rest_framework import serializers
from .models import Poliza, Beneficiario, TutorLegal, ExpedienteDocumentacion, RenovacionPoliza


class TutorLegalSerializer(serializers.ModelSerializer):
    class Meta:
        model = TutorLegal
        fields = "__all__"


class BeneficiarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Beneficiario
        fields = "__all__"

    # Regla de negocio: Validar que el porcentaje no sea negativo ni mayor a 100
    def validate_porcentaje_asignado(self, value):
        if value <= 0 or value > 100:
            raise serializers.ValidationError(
                "El porcentaje debe estar entre 0.01 y 100."
            )
        return value


class ExpedienteDocumentacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpedienteDocumentacion
        fields = "__all__"
        # CRÍTICO: Estos campos solo los modifica el staff mediante los endpoints de validar/rechazar
        read_only_fields = [
            "validado_por_analista",
            "observaciones_analista",
            "fecha_actualizacion",
        ]

    def validate(self, data):
        """
        Validación de negocio: Los documentos básicos de KYC son obligatorios
        para poder procesar el expediente.
        """
        # Si es una actualización parcial (PATCH), solo validamos lo que viene en data
        # Si es creación (POST), validamos todo.

        errores = {}
        campos_obligatorios = {
            "ci_anverso_url": "La URL del carnet (anverso) es obligatoria.",
            "ci_reverso_url": "La URL del carnet (reverso) es obligatoria.",
            "domicilio_url": "La URL del comprobante de domicilio es obligatoria.",
        }

        # Solo validamos obligatoriedad si estamos creando el expediente
        if self.instance is None:
            for campo, mensaje in campos_obligatorios.items():
                if not data.get(campo):
                    errores[campo] = mensaje

        if errores:
            raise serializers.ValidationError(errores)

        return data


class PolizaSerializer(serializers.ModelSerializer):
    beneficiarios = BeneficiarioSerializer(many=True, read_only=True)
    expediente = ExpedienteDocumentacionSerializer(
        source="cotizacion.expediente", read_only=True
    )
    # Campos extra para el frontend
    cliente_email = serializers.SerializerMethodField()
    cliente_nombre = serializers.SerializerMethodField()
    plan_nombre = serializers.SerializerMethodField()

    def get_cliente_email(self, obj):
        return obj.cotizacion.cliente.email if obj.cotizacion_id else None

    def get_cliente_nombre(self, obj):
        c = obj.cotizacion.cliente
        return c.get_full_name() or c.email

    def get_plan_nombre(self, obj):
        return obj.cotizacion.plan.nombre if obj.cotizacion_id else None

    class Meta:
        model = Poliza
        fields = "__all__"


# ─────────────────────────────────────────────────────────
# CU-18 — Renovación de Póliza
# ─────────────────────────────────────────────────────────

class RenovacionPolizaSerializer(serializers.ModelSerializer):
    """
    Serializer completo para consultar el historial de una renovación.
    Incluye datos de la póliza original y de la nueva póliza generada.
    """
    poliza_original_numero = serializers.CharField(
        source="poliza_original.numero_poliza", read_only=True
    )
    poliza_nueva_numero = serializers.CharField(
        source="poliza_nueva.numero_poliza", read_only=True, default=None
    )
    estado_display = serializers.CharField(
        source="get_estado_display", read_only=True
    )

    class Meta:
        model = RenovacionPoliza
        fields = [
            "id",
            "poliza_original",
            "poliza_original_numero",
            "poliza_nueva",
            "poliza_nueva_numero",
            "agente_tramitador",
            "estado",
            "estado_display",
            "motivo_solicitud",
            "observaciones_analista",
            "nuevo_plazo_anios",
            "nueva_prima_facturada",
            "porcentaje_ajuste_prima",
            "fecha_solicitud",
            "fecha_resolucion",
        ]
        read_only_fields = [
            "poliza_nueva",
            "poliza_nueva_numero",
            "agente_tramitador",
            "estado",
            "estado_display",
            "nueva_prima_facturada",
            "fecha_solicitud",
            "fecha_resolucion",
        ]


class SolicitudRenovacionSerializer(serializers.Serializer):
    """
    Serializer liviano para validar la solicitud inicial del cliente/agente
    al pedir renovar una póliza (POST /api/polizas/{id}/solicitar_renovacion/).
    """
    motivo_solicitud = serializers.CharField(
        required=True,
        min_length=10,
        help_text="Descripción del motivo de renovación (mínimo 10 caracteres)",
    )
    nuevo_plazo_anios = serializers.IntegerField(
        required=False,
        default=1,
        min_value=1,
        max_value=30,
        help_text="Nuevo plazo en años para la póliza renovada (1-30)",
    )


class AprobarRenovacionSerializer(serializers.Serializer):
    """
    Serializer para que el administrador apruebe una renovación pendiente
    (POST /api/renovaciones/{id}/aprobar/).
    """
    observaciones_analista = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        help_text="Notas adicionales del analista (opcional)",
    )
    porcentaje_ajuste_prima = serializers.DecimalField(
        required=False,
        max_digits=5,
        decimal_places=2,
        default=0,
        min_value=0,
        max_value=100,
        help_text="Porcentaje de incremento sobre la prima original (0 = sin ajuste)",
    )


class RechazarRenovacionSerializer(serializers.Serializer):
    """
    Serializer para que el administrador rechace una renovación pendiente
    (POST /api/renovaciones/{id}/rechazar/).
    """
    observaciones_analista = serializers.CharField(
        required=True,
        min_length=5,
        help_text="Motivo del rechazo (obligatorio)",
    )
