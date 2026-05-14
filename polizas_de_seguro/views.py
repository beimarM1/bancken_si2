from django.db import transaction
from django.utils.crypto import get_random_string
from django.utils import timezone
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import Poliza, Beneficiario, TutorLegal, ExpedienteDocumentacion, RenovacionPoliza
from .serializers import (
    PolizaSerializer,
    BeneficiarioSerializer,
    TutorLegalSerializer,
    ExpedienteDocumentacionSerializer,
    RenovacionPolizaSerializer,
    SolicitudRenovacionSerializer,
    AprobarRenovacionSerializer,
    RechazarRenovacionSerializer,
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
    queryset = Poliza.objects.select_related(
        "cotizacion__cliente", "cotizacion__plan", "cotizacion__expediente"
    ).prefetch_related("beneficiarios")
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

        # Verificar que no exista ya una póliza ACTIVA para esta cotización
        if cotizacion.polizas.filter(estado__in=["ACTIVA", "SUSPENDIDA"]).exists():
            return Response(
                {"error": "Esta cotización ya tiene una póliza activa emitida"},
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

    # ─────────────────────────────────────────────────────────
    # CU-18 — Acciones de Renovación en PolizaViewSet
    # ─────────────────────────────────────────────────────────

    @action(detail=False, methods=["get"], url_path="proximas_a_vencer")
    def proximas_a_vencer(self, request):
        """
        GET /api/polizas/proximas_a_vencer/?dias=30
        Lista las pólizas ACTIVAS cuya fecha de vencimiento está dentro
        del número de días indicado (por defecto 30).
        Útil para alertas proactivas de renovación.
        """
        dias = int(request.query_params.get("dias", 30))
        hoy = date.today()
        limite = hoy + timedelta(days=dias)

        polizas_qs = self.get_queryset().filter(
            estado="ACTIVA",
            fecha_vencimiento__gte=hoy,
            fecha_vencimiento__lte=limite,
        ).order_by("fecha_vencimiento")

        serializer = self.get_serializer(polizas_qs, many=True)
        return Response(
            {
                "dias_consultados": dias,
                "total": polizas_qs.count(),
                "polizas": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], url_path="solicitar_renovacion")
    def solicitar_renovacion(self, request, pk=None):
        """
        POST /api/polizas/{id}/solicitar_renovacion/
        El cliente o agente solicita la renovación de una póliza activa o vencida.
        Crea una RenovacionPoliza en estado PENDIENTE.
        Body: { "motivo_solicitud": "...", "nuevo_plazo_anios": 1 }
        """
        poliza = self.get_object()

        # Validar que la póliza esté en estado renovable
        if poliza.estado not in ("ACTIVA", "VENCIDA"):
            return Response(
                {
                    "error": (
                        f"No se puede solicitar renovación de una póliza en estado '{poliza.estado}'. "
                        "Solo se permiten pólizas ACTIVA o VENCIDA."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Verificar que no haya ya una solicitud PENDIENTE para esta póliza
        if poliza.renovaciones.filter(estado="PENDIENTE").exists():
            return Response(
                {"error": "Ya existe una solicitud de renovación PENDIENTE para esta póliza."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = SolicitudRenovacionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        renovacion = RenovacionPoliza.objects.create(
            poliza_original=poliza,
            motivo_solicitud=serializer.validated_data["motivo_solicitud"],
            nuevo_plazo_anios=serializer.validated_data.get("nuevo_plazo_anios", 1),
            estado="PENDIENTE",
        )

        return Response(
            {
                "mensaje": "Solicitud de renovación registrada. Pendiente de revisión por un analista.",
                "renovacion_id": renovacion.id,
                "poliza": poliza.numero_poliza,
                "estado": renovacion.get_estado_display(),
                "fecha_solicitud": renovacion.fecha_solicitud,
            },
            status=status.HTTP_201_CREATED,
        )


# ─────────────────────────────────────────────────────────
# CU-18 — ViewSet dedicado para gestionar Renovaciones
# ─────────────────────────────────────────────────────────

class RenovacionPolizaViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet de solo lectura (list / retrieve) para el historial de renovaciones.
    Las acciones de escritura (aprobar / rechazar) son endpoints personalizados.
    """
    queryset = RenovacionPoliza.objects.select_related(
        "poliza_original", "poliza_nueva", "agente_tramitador"
    ).all()
    serializer_class = RenovacionPolizaSerializer

    @action(detail=True, methods=["post"])
    def aprobar(self, request, pk=None):
        """
        POST /api/renovaciones/{id}/aprobar/
        El administrador aprueba la solicitud de renovación.
        Se genera una nueva Póliza clonando la original y se marcan
        la póliza antigua como RENOVADA y la renovación como APROBADA.
        Body: { "observaciones_analista": "...", "porcentaje_ajuste_prima": 5 }
        """
        renovacion = self.get_object()

        if renovacion.estado != "PENDIENTE":
            return Response(
                {"error": f"Esta renovación ya fue procesada (estado: {renovacion.get_estado_display()})."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AprobarRenovacionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        datos = serializer.validated_data
        poliza_original = renovacion.poliza_original

        try:
            with transaction.atomic():
                # 1. Calcular la nueva prima con ajuste porcentual
                pct_ajuste = float(datos.get("porcentaje_ajuste_prima", 0))
                prima_original = float(poliza_original.prima_final_facturada)
                nueva_prima = prima_original * (1 + pct_ajuste / 100)

                # 2. Calcular fechas de la nueva póliza
                # La nueva vigencia empieza justo al vencer la anterior (o desde hoy si ya venció)
                hoy = date.today()
                fecha_inicio_nueva = max(poliza_original.fecha_vencimiento, hoy)
                plazo = renovacion.nuevo_plazo_anios
                fecha_vencimiento_nueva = fecha_inicio_nueva + relativedelta(years=plazo)

                # 3. Crear la nueva Póliza
                nuevo_numero = (
                    f"POL-REN-{poliza_original.numero_poliza}-{get_random_string(4).upper()}"
                )
                nueva_poliza = Poliza.objects.create(
                    tenant=poliza_original.tenant,
                    cotizacion=poliza_original.cotizacion,
                    numero_poliza=nuevo_numero,
                    estado="ACTIVA",
                    fecha_inicio_vigencia=fecha_inicio_nueva,
                    fecha_vencimiento=fecha_vencimiento_nueva,
                    prima_final_facturada=round(nueva_prima, 2),
                )

                # 4. Clonar beneficiarios de la póliza original a la nueva
                for beneficiario in poliza_original.beneficiarios.all():
                    Beneficiario.objects.create(
                        poliza=nueva_poliza,
                        tutor_legal=beneficiario.tutor_legal,
                        nombre_completo=beneficiario.nombre_completo,
                        documento_identidad=beneficiario.documento_identidad,
                        fecha_nacimiento=beneficiario.fecha_nacimiento,
                        parentesco=beneficiario.parentesco,
                        porcentaje_asignado=beneficiario.porcentaje_asignado,
                    )

                # 5. Marcar la póliza original como RENOVADA
                poliza_original.estado = "RENOVADA"
                poliza_original.save(update_fields=["estado"])

                # 6. Actualizar la Renovación con el resultado
                renovacion.estado = "APROBADA"
                renovacion.poliza_nueva = nueva_poliza
                renovacion.agente_tramitador = request.user if request.user.is_authenticated else None
                renovacion.observaciones_analista = datos.get("observaciones_analista", "")
                renovacion.porcentaje_ajuste_prima = pct_ajuste
                renovacion.nueva_prima_facturada = round(nueva_prima, 2)
                renovacion.fecha_resolucion = timezone.now()
                renovacion.save()

            return Response(
                {
                    "mensaje": "Renovación aprobada. Nueva póliza generada con éxito.",
                    "renovacion_id": renovacion.id,
                    "poliza_original": poliza_original.numero_poliza,
                    "poliza_nueva": nueva_poliza.numero_poliza,
                    "nueva_prima": round(nueva_prima, 2),
                    "vigencia_nueva": {
                        "inicio": fecha_inicio_nueva,
                        "vencimiento": fecha_vencimiento_nueva,
                    },
                },
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {"error": f"Error al aprobar la renovación: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=True, methods=["post"])
    def rechazar(self, request, pk=None):
        """
        POST /api/renovaciones/{id}/rechazar/
        El administrador rechaza la solicitud de renovación con un motivo obligatorio.
        Body: { "observaciones_analista": "Motivo del rechazo..." }
        """
        renovacion = self.get_object()

        if renovacion.estado != "PENDIENTE":
            return Response(
                {"error": f"Esta renovación ya fue procesada (estado: {renovacion.get_estado_display()})."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = RechazarRenovacionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        renovacion.estado = "RECHAZADA"
        renovacion.observaciones_analista = serializer.validated_data["observaciones_analista"]
        renovacion.agente_tramitador = request.user if request.user.is_authenticated else None
        renovacion.fecha_resolucion = timezone.now()
        renovacion.save()

        return Response(
            {
                "mensaje": "Renovación rechazada.",
                "renovacion_id": renovacion.id,
                "poliza": renovacion.poliza_original.numero_poliza,
                "motivo": renovacion.observaciones_analista,
            },
            status=status.HTTP_200_OK,
        )
