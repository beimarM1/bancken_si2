from django.db import transaction
from django.utils.crypto import get_random_string
from datetime import date
from dateutil.relativedelta import relativedelta
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import Poliza, Beneficiario, TutorLegal, ExpedienteDocumentacion
from .serializers import (
    PolizaSerializer,
    BeneficiarioSerializer,
    TutorLegalSerializer,
    ExpedienteDocumentacionSerializer,
)
from cotizaciones.models import Cotizacion
from tenants.mixins import TenantMixin  # Multi-Tenant SaaS


class TutorLegalViewSet(viewsets.ModelViewSet):
    queryset = TutorLegal.objects.all()
    serializer_class = TutorLegalSerializer


class BeneficiarioViewSet(viewsets.ModelViewSet):
    queryset = Beneficiario.objects.all()
    serializer_class = BeneficiarioSerializer


class ExpedienteDocumentacionViewSet(viewsets.ModelViewSet):
    queryset = ExpedienteDocumentacion.objects.all()
    serializer_class = ExpedienteDocumentacionSerializer

    @action(detail=True, methods=["post"])
    def validar(self, request, pk=None):
        """
        POST /api/expedientes/{id}/validar/
        Endpoint para que un analista apruebe los documentos.
        """
        expediente = self.get_object()

        # Cambiamos el estado a validado
        expediente.validado_por_analista = True
        expediente.save()

        return Response(
            {
                "mensaje": "Expediente validado con éxito. Ya se puede emitir la póliza.",
                "expediente_id": expediente.id,
                "validado": expediente.validado_por_analista,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def rechazar(self, request, pk=None):
        """
        POST /api/expedientes/{id}/rechazar/
        Body: { "motivo": "La foto del CI está borrosa" }
        """
        expediente = self.get_object()
        motivo = request.data.get("motivo")

        if not motivo:
            return Response(
                {"error": "Debe proporcionar un motivo para el rechazo."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        expediente.validado_por_analista = False
        expediente.observaciones_analista = motivo
        expediente.save()

        return Response(
            {
                "mensaje": "Expediente marcado como rechazado.",
                "motivo_registrado": motivo,
            },
            status=status.HTTP_200_OK,
        )


class PolizaViewSet(TenantMixin, viewsets.ModelViewSet):
    queryset = Poliza.objects.all()
    serializer_class = PolizaSerializer

    @action(detail=False, methods=["post"])
    def emitir(self, request):
        """
        POST /api/polizas/emitir/
        Crea la póliza y registra beneficiarios a partir de una cotización ACEPTADA y VALIDADA.
        """
        cotizacion_id = request.data.get("cotizacion_id")
        beneficiarios_data = request.data.get("beneficiarios", [])

        if not cotizacion_id:
            return Response(
                {"error": "Debe proporcionar cotizacion_id"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not beneficiarios_data:
            return Response(
                {"error": "Debe asignar al menos un beneficiario para emitir la póliza."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Usamos select_related para traer los datos del cliente y plan en una sola consulta
            cotizacion = Cotizacion.objects.select_related("cliente", "plan").get(
                id=cotizacion_id
            )
        except Cotizacion.DoesNotExist:
            return Response(
                {"error": "Cotización no encontrada"}, status=status.HTTP_404_NOT_FOUND
            )

        # 1. Validaciones de Estado y Duplicidad
        if cotizacion.estado != "ACEPTADA":
            return Response(
                {"error": f"Estado inválido: {cotizacion.estado}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if hasattr(cotizacion, "poliza_emitida"):
            return Response(
                {"error": "Esta cotización ya tiene una póliza emitida"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2. Validación de Expediente (KYC)
        if (
            not hasattr(cotizacion, "expediente")
            or not cotizacion.expediente.validado_por_analista
        ):
            return Response(
                {"error": "Documentación pendiente de validación por un analista."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 3. Verificación de Seguridad Médica
        if hasattr(cotizacion, "orden_medica") and hasattr(
            cotizacion.orden_medica, "dictamen"
        ):
            if cotizacion.orden_medica.dictamen.conclusion == "NO_APTO":
                return Response(
                    {"error": "Dictamen médico NO APTO. Emisión bloqueada."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            with transaction.atomic():
                # 4. Creación de la Póliza
                numero_poliza = f"POL-{cotizacion.id}-{get_random_string(6).upper()}"
                fecha_inicio = date.today()
                fecha_vencimiento = fecha_inicio + relativedelta(years=cotizacion.plazo_anios)

                poliza = Poliza.objects.create(
                    tenant=self._get_tenant_or_403(),
                    cotizacion=cotizacion,
                    numero_poliza=numero_poliza,
                    estado="ACTIVA",
                    fecha_inicio_vigencia=fecha_inicio,
                    fecha_vencimiento=fecha_vencimiento,
                    prima_final_facturada=cotizacion.prima_ajustada_anual,
                )

                # 5. Registro de Beneficiarios y Tutores
                for b_data in beneficiarios_data:
                    tutor_instancia = None
                    
                    # ¿Viene con datos de tutor? (Normalmente para menores de edad)
                    if "tutor" in b_data and b_data["tutor"]:
                        t_data = b_data["tutor"]
                        tutor_instancia, _ = TutorLegal.objects.get_or_create(
                            documento_identidad=t_data["documento_identidad"],
                            defaults={
                                "nombre_completo": t_data["nombre_completo"],
                                "fecha_nacimiento": t_data["fecha_nacimiento"],
                                "telefono": t_data.get("telefono", ""),
                                "direccion": t_data.get("direccion", "")
                            }
                        )

                    # Creamos el beneficiario vinculado a la nueva póliza
                    Beneficiario.objects.create(
                        poliza=poliza,
                        nombre_completo=b_data["nombre_completo"],
                        parentesco=b_data["parentesco"],
                        porcentaje_asignado=b_data["porcentaje_asignado"],
                        fecha_nacimiento=b_data["fecha_nacimiento"],
                        documento_identidad=b_data.get("documento_identidad"),
                        tutor_legal=tutor_instancia
                    )

            # 6. Respuesta Final
            serializer = self.get_serializer(poliza)
            return Response(
                {
                    "mensaje": "Póliza emitida y beneficiarios registrados con éxito.",
                    "poliza": serializer.data
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as e:
            return Response(
                {"error": f"Error crítico en la emisión: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
