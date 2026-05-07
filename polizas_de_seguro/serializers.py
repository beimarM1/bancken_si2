from rest_framework import serializers
from .models import Poliza, Beneficiario, TutorLegal, ExpedienteDocumentacion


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
    # Anidamos los beneficiarios para que al consultar una póliza,
    # te devuelva automáticamente la lista de quiénes la heredan.
    beneficiarios = BeneficiarioSerializer(many=True, read_only=True)
    # Anidamos el expediente (OneToOne con cotización)
    expediente = ExpedienteDocumentacionSerializer(
        source="cotizacion.expediente", read_only=True
    )

    class Meta:
        model = Poliza
        fields = "__all__"
