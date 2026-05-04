from datetime import date, timedelta
from decimal import Decimal
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import OrdenMedica, ResultadoMedico, DictamenMedico
from .serializers import (
    OrdenMedicaSerializer,
    OrdenMedicaListSerializer,
    ResultadoMedicoSerializer,
    DictamenMedicoSerializer,
)
from cotizaciones.models import Cotizacion


# ---------------------------------------------------------------------------
# LÓGICA: Determinar exámenes requeridos según capital y edad
# ---------------------------------------------------------------------------
def _determinar_examenes(capital: Decimal, edad: int) -> list:
    """
    Regla de negocio: los exámenes requeridos se determinan
    automáticamente según el capital asegurado y la edad del cliente.
    """
    examenes = []

    # Exámenes base siempre requeridos
    examenes.append("Examen general de sangre (hemograma completo)")
    examenes.append("Examen general de orina")
    examenes.append("Electrocardiograma (ECG) en reposo")

    # Según edad
    if edad >= 40:
        examenes.append("Perfil lipídico (colesterol total, HDL, LDL, triglicéridos)")
        examenes.append("Glicemia en ayunas")
    if edad >= 50:
        examenes.append("Radiografía de tórax")
        examenes.append("PSA (Antígeno prostático específico) — hombres mayores de 50")

    # Según capital
    if capital >= Decimal("100000"):
        examenes.append("Prueba de esfuerzo (ergometría)")
        examenes.append("Perfil hepático y renal completo")
    if capital >= Decimal("250000"):
        examenes.append("Ecocardiograma")
        examenes.append("Espirometría")
        examenes.append("Marcadores tumorales básicos")
    if capital >= Decimal("500000"):
        examenes.append("Resonancia magnética cerebral")
        examenes.append("Evaluación psicológica")
        examenes.append("Examen oftalmológico completo")

    return examenes


# ---------------------------------------------------------------------------
# CU11 — Generar Orden Médica
# ---------------------------------------------------------------------------
class GenerarOrdenMedicaView(APIView):
    """
    POST /api/ordenes-medicas/generar/
    Body: { "cotizacion_id": 1 }

    Genera automáticamente la orden médica si el capital >= umbral del plan.
    Solo el staff puede generarla manualmente (también se puede disparar
    automáticamente desde AceptarCotizacionView en el futuro).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cotizacion_id = request.data.get("cotizacion_id")
        if not cotizacion_id:
            return Response({"error": "El campo 'cotizacion_id' es obligatorio."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            if request.user.is_staff:
                cotizacion = Cotizacion.objects.get(pk=cotizacion_id)
            else:
                cotizacion = Cotizacion.objects.get(pk=cotizacion_id, cliente=request.user)
        except Cotizacion.DoesNotExist:
            return Response({"error": "Cotización no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        if cotizacion.estado != "ACEPTADA":
            return Response(
                {"error": "Solo se puede generar una orden médica para cotizaciones ACEPTADAS."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Verificar que no exista ya una orden para esta cotización
        if hasattr(cotizacion, "orden_medica"):
            return Response(
                {
                    "mensaje": "Ya existe una orden médica para esta cotización.",
                    "orden_id": cotizacion.orden_medica.id,
                },
                status=status.HTTP_200_OK,
            )

        # Verificar umbral de capital
        if cotizacion.capital_asegurado < cotizacion.plan.umbral_examen_medico:
            return Response(
                {
                    "mensaje": f"Esta cotización no requiere examen médico. El capital asegurado "
                               f"(${cotizacion.capital_asegurado}) es menor al umbral del plan "
                               f"(${cotizacion.plan.umbral_examen_medico}).",
                    "requiere_examen": False,
                },
                status=status.HTTP_200_OK,
            )

        # Calcular edad del cliente
        cliente = cotizacion.cliente
        edad = 0
        if cliente.fecha_nacimiento:
            from dateutil.relativedelta import relativedelta
            from django.utils import timezone
            edad = relativedelta(timezone.now().date(), cliente.fecha_nacimiento).years

        # Determinar exámenes automáticamente
        examenes = _determinar_examenes(cotizacion.capital_asegurado, edad)

        # Crear la orden médica
        orden = OrdenMedica.objects.create(
            cotizacion=cotizacion,
            cliente=cliente,
            examenes_requeridos=examenes,
            estado="PENDIENTE",
            fecha_limite=date.today() + timedelta(days=30),
            notas_adicionales=(
                f"Orden generada automáticamente. Capital asegurado: ${cotizacion.capital_asegurado}. "
                f"Plan: {cotizacion.plan.nombre}."
            )
        )

        serializer = OrdenMedicaSerializer(orden)
        return Response(
            {
                "mensaje": "Orden médica generada exitosamente.",
                "orden_medica": serializer.data,
                "total_examenes_requeridos": len(examenes),
            },
            status=status.HTTP_201_CREATED,
        )


# ---------------------------------------------------------------------------
# Listar órdenes médicas
# ---------------------------------------------------------------------------
class OrdenMedicaListView(generics.ListAPIView):
    """
    GET /api/ordenes-medicas/
    Staff ve todas; cliente solo las suyas.
    """
    serializer_class = OrdenMedicaListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = OrdenMedica.objects.select_related("cotizacion", "cliente").prefetch_related("resultados")
        if self.request.user.is_staff:
            return qs
        return qs.filter(cliente=self.request.user)


# ---------------------------------------------------------------------------
# Detalle de una orden médica
# ---------------------------------------------------------------------------
class OrdenMedicaDetailView(generics.RetrieveAPIView):
    """
    GET /api/ordenes-medicas/{id}/
    """
    serializer_class = OrdenMedicaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = OrdenMedica.objects.select_related("cotizacion", "cliente").prefetch_related(
            "resultados", "dictamen"
        )
        if self.request.user.is_staff:
            return qs
        return qs.filter(cliente=self.request.user)


# ---------------------------------------------------------------------------
# CU12 — Cargar resultado médico
# ---------------------------------------------------------------------------
class CargarResultadoView(APIView):
    """
    POST /api/ordenes-medicas/{orden_id}/resultados/
    Carga un resultado de examen médico. Acepta archivos (multipart).
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, orden_id):
        try:
            orden = OrdenMedica.objects.get(pk=orden_id)
        except OrdenMedica.DoesNotExist:
            return Response({"error": "Orden médica no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        if orden.estado == "COMPLETADA":
            return Response(
                {"error": "No se pueden agregar resultados a una orden ya completada."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ResultadoMedicoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        resultado = serializer.save(orden=orden, cargado_por=request.user)

        # Actualizar estado de la orden a EN_PROCESO si estaba PENDIENTE
        if orden.estado == "PENDIENTE":
            orden.estado = "EN_PROCESO"
            orden.save()

        return Response(
            {
                "mensaje": "Resultado médico cargado exitosamente.",
                "resultado": ResultadoMedicoSerializer(resultado).data,
                "total_resultados_cargados": orden.resultados.count(),
                "total_examenes_requeridos": len(orden.examenes_requeridos),
            },
            status=status.HTTP_201_CREATED,
        )

    def get(self, request, orden_id):
        """GET /api/ordenes-medicas/{orden_id}/resultados/ — Ver resultados."""
        try:
            if request.user.is_staff:
                orden = OrdenMedica.objects.get(pk=orden_id)
            else:
                orden = OrdenMedica.objects.get(pk=orden_id, cliente=request.user)
        except OrdenMedica.DoesNotExist:
            return Response({"error": "Orden médica no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        resultados = orden.resultados.all()
        serializer = ResultadoMedicoSerializer(resultados, many=True)
        return Response(serializer.data)


# ---------------------------------------------------------------------------
# Emitir dictamen médico
# ---------------------------------------------------------------------------
class EmitirDictamenView(APIView):
    """
    POST /api/ordenes-medicas/{orden_id}/dictamen/
    Solo personal médico / staff puede emitir el dictamen.
    """
    permission_classes = [IsAdminUser]

    def post(self, request, orden_id):
        try:
            orden = OrdenMedica.objects.get(pk=orden_id)
        except OrdenMedica.DoesNotExist:
            return Response({"error": "Orden médica no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        if hasattr(orden, "dictamen"):
            return Response(
                {"error": "Esta orden ya tiene un dictamen emitido.", "dictamen_id": orden.dictamen.id},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = DictamenMedicoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        dictamen = serializer.save(orden=orden, medico=request.user)

        # Marcar la orden como completada
        orden.estado = "COMPLETADA"
        orden.save()

        # Si el dictamen es NO_APTO, rechazar también la cotización
        if dictamen.conclusion == "NO_APTO":
            cotizacion = orden.cotizacion
            cotizacion.estado = "RECHAZADA"
            cotizacion.notas = (
                cotizacion.notas + "\n[Dictamen médico: NO APTO] " + (dictamen.observaciones or "")
            ).strip()
            cotizacion.save()

        return Response(
            {
                "mensaje": f"Dictamen emitido: {dictamen.get_conclusion_display()}.",
                "dictamen": DictamenMedicoSerializer(dictamen).data,
                "impacto_en_cotizacion": (
                    f"Se aplicará un recargo del {dictamen.impacto_prima_pct}% sobre la prima."
                    if dictamen.conclusion == "APTO_RESERVA"
                    else "Sin impacto adicional." if dictamen.conclusion == "APTO"
                    else "La cotización fue marcada como RECHAZADA."
                ),
            },
            status=status.HTTP_201_CREATED,
        )
