from datetime import timedelta
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated  # IsAdminUser

from .models import Cotizacion
from .serializers import CalcularCotizacionSerializer, CotizacionSerializer
from .motor import calcular_score_riesgo, calcular_prima, recomendar_planes
from planes_de_seguro.models import PlanDeSeguro
from planes_de_seguro.serializers import PlanDeSeguroListSerializer
from tenants.mixins import TenantMixin  # Multi-Tenant SaaS

DIAS_VALIDEZ_COTIZACION = 30  # La cotización expira a los 30 días


# ---------------------------------------------------------------------------
# CU10 + CU13 — Calcular cotización (Motor actuarial + Scoring IA)
# ---------------------------------------------------------------------------
class CalcularCotizacionView(TenantMixin, APIView):
    """
    POST /api/cotizaciones/calcular/

    Recibe los datos del cliente + plan + cuestionario de salud.
    Retorna la prima calculada y el nivel de riesgo evaluado por IA.
    """

    # permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CalcularCotizacionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        tenant = self._get_tenant_or_403()


        # Determinar el cliente: el que hace la petición o uno indicado por el staff
        cliente = data.get("cliente") or request.user
        if data.get("cliente") and not request.user.is_staff:
            return Response(
                {"error": "Solo el staff puede cotizar a nombre de otro cliente."},
                status=status.HTTP_403_FORBIDDEN,
            )

        plan = data["plan"]
        clausulas = data.get("clausulas_adicionales", [])

        # ── CU13: Scoring de riesgo IA ──────────────────────────────────────
        resultado_riesgo = calcular_score_riesgo(cliente, request.data)

        if resultado_riesgo["nivel"] == "RECHAZADO":
            # Creamos la cotización pero en estado RECHAZADA
            cotizacion = Cotizacion.objects.create(
                tenant=tenant,
                cliente=cliente,
                plan=plan,
                capital_asegurado=data["capital_asegurado"],
                plazo_anios=data["plazo_anios"],
                frecuencia_pago=data["frecuencia_pago"],
                peso_kg=data.get("peso_kg"),
                altura_cm=data.get("altura_cm"),
                tiene_diabetes=data.get("tiene_diabetes", False),
                tiene_hipertension=data.get("tiene_hipertension", False),
                tiene_enfermedad_cardiaca=data.get("tiene_enfermedad_cardiaca", False),
                tiene_cancer_historial=data.get("tiene_cancer_historial", False),
                tiene_enfermedad_respiratoria=data.get(
                    "tiene_enfermedad_respiratoria", False
                ),
                otras_enfermedades=data.get("otras_enfermedades", ""),
                consume_alcohol_frecuente=data.get("consume_alcohol_frecuente", False),
                practica_deportes_riesgo=data.get("practica_deportes_riesgo", False),
                notas=data.get("notas", ""),
                score_riesgo=resultado_riesgo["score"],
                nivel_riesgo=resultado_riesgo["nivel"],
                detalle_riesgo=resultado_riesgo["detalle"],
                estado="RECHAZADA",
                fecha_expiracion=timezone.now()
                + timedelta(days=DIAS_VALIDEZ_COTIZACION),
            )
            if clausulas:
                cotizacion.clausulas_adicionales.set(clausulas)

            return Response(
                {
                    "mensaje": "Cotización rechazada automáticamente. El perfil de riesgo del cliente no cumple los criterios de aceptación.",
                    "score_riesgo": resultado_riesgo["score"],
                    "nivel_riesgo": "RECHAZADO",
                    "detalle_riesgo": resultado_riesgo["detalle"],
                    "cotizacion_id": cotizacion.id,
                },
                status=status.HTTP_200_OK,
            )

        # ── CU10: Motor Actuarial ─────────────────────────────────────────
        resultado_prima = calcular_prima(
            plan=plan,
            capital_asegurado=data["capital_asegurado"],
            fecha_nacimiento=cliente.fecha_nacimiento,
            frecuencia_pago=data["frecuencia_pago"],
            nivel_riesgo=resultado_riesgo["nivel"],
            clausulas=clausulas,
        )

        # ── Guardar cotización ─────────────────────────────────────────────
        cotizacion = Cotizacion.objects.create(
            tenant=tenant,
            cliente=cliente,
            plan=plan,
            capital_asegurado=data["capital_asegurado"],
            plazo_anios=data["plazo_anios"],
            frecuencia_pago=data["frecuencia_pago"],
            peso_kg=data.get("peso_kg"),
            altura_cm=data.get("altura_cm"),
            tiene_diabetes=data.get("tiene_diabetes", False),
            tiene_hipertension=data.get("tiene_hipertension", False),
            tiene_enfermedad_cardiaca=data.get("tiene_enfermedad_cardiaca", False),
            tiene_cancer_historial=data.get("tiene_cancer_historial", False),
            tiene_enfermedad_respiratoria=data.get(
                "tiene_enfermedad_respiratoria", False
            ),
            otras_enfermedades=data.get("otras_enfermedades", ""),
            consume_alcohol_frecuente=data.get("consume_alcohol_frecuente", False),
            practica_deportes_riesgo=data.get("practica_deportes_riesgo", False),
            notas=data.get("notas", ""),
            # Resultados IA
            score_riesgo=resultado_riesgo["score"],
            nivel_riesgo=resultado_riesgo["nivel"],
            detalle_riesgo=resultado_riesgo["detalle"],
            # Resultados actuariales
            prima_base_anual=resultado_prima["prima_base_anual"],
            prima_ajustada_anual=resultado_prima["prima_ajustada_anual"],
            prima_por_frecuencia=resultado_prima["prima_por_frecuencia"],
            estado="PENDIENTE",
            fecha_expiracion=timezone.now() + timedelta(days=DIAS_VALIDEZ_COTIZACION),
        )
        if clausulas:
            cotizacion.clausulas_adicionales.set(clausulas)

        return Response(
            {
                "mensaje": "Cotización calculada exitosamente.",
                "cotizacion_id": cotizacion.id,
                "cliente": cliente.get_full_name() or cliente.email,
                "plan": plan.nombre,
                "capital_asegurado": float(data["capital_asegurado"]),
                "plazo_anios": data["plazo_anios"],
                "frecuencia_pago": data["frecuencia_pago"],
                # IA
                "evaluacion_riesgo": {
                    "score_riesgo": resultado_riesgo["score"],
                    "nivel_riesgo": resultado_riesgo["nivel"],
                    "detalle": resultado_riesgo["detalle"],
                },
                # Prima
                "prima": {
                    "base_anual": float(resultado_prima["prima_base_anual"]),
                    "ajustada_anual": float(resultado_prima["prima_ajustada_anual"]),
                    f"por_{data['frecuencia_pago'].lower()}": float(
                        resultado_prima["prima_por_frecuencia"]
                    ),
                    "detalle_calculo": resultado_prima["detalle_calculo"],
                },
                "estado": "PENDIENTE",
                "valida_hasta": cotizacion.fecha_expiracion,
            },
            status=status.HTTP_201_CREATED,
        )


# ---------------------------------------------------------------------------
# Listar cotizaciones
# ---------------------------------------------------------------------------
class CotizacionListView(TenantMixin, generics.ListAPIView):
    """
    GET /api/cotizaciones/
    Clientes ven solo las suyas; staff ve todas.
    """

    serializer_class = CotizacionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Cotizacion.objects.select_related("cliente", "plan").prefetch_related(
            "clausulas_adicionales", "expediente"
        )
        if user.is_staff:
            return qs
        return qs.filter(cliente=user)


# ---------------------------------------------------------------------------
# Detalle de una cotización
# ---------------------------------------------------------------------------
class CotizacionDetailView(TenantMixin, generics.RetrieveAPIView):
    """
    GET /api/cotizaciones/{id}/
    """

    serializer_class = CotizacionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Cotizacion.objects.select_related("cliente", "plan").prefetch_related(
            "clausulas_adicionales", "expediente"
        )
        if user.is_staff:
            return qs
        return qs.filter(cliente=user)


# ---------------------------------------------------------------------------
# Aceptar cotización
# ---------------------------------------------------------------------------
class AceptarCotizacionView(TenantMixin, APIView):
    """
    POST /api/cotizaciones/{pk}/aceptar/

    Cambia el estado de PENDIENTE a ACEPTADA.
    Si el capital >= umbral del plan, indica que se necesita orden médica.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        self._get_tenant_or_403()
        try:
            if request.user.is_staff:
                cotizacion = Cotizacion.objects.get(pk=pk)
            else:
                cotizacion = Cotizacion.objects.get(pk=pk, cliente=request.user)
        except Cotizacion.DoesNotExist:
            return Response(
                {"error": "Cotización no encontrada."}, status=status.HTTP_404_NOT_FOUND
            )

        if cotizacion.estado != "PENDIENTE":
            return Response(
                {
                    "error": f"Solo se pueden aceptar cotizaciones en estado PENDIENTE. Estado actual: {cotizacion.estado}"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if cotizacion.nivel_riesgo == "RECHAZADO":
            return Response(
                {
                    "error": "Esta cotización fue rechazada por el motor de riesgo. No puede ser aceptada."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        cotizacion.estado = "ACEPTADA"
        cotizacion.save()

        # Verificar si se requiere examen médico
        requiere_examen = (
            cotizacion.capital_asegurado >= cotizacion.plan.umbral_examen_medico
        )

        return Response(
            {
                "mensaje": "Cotización aceptada exitosamente.",
                "cotizacion_id": cotizacion.id,
                "estado": "ACEPTADA",
                "requiere_examen_medico": requiere_examen,
                "proximo_paso": (
                    "Generar orden médica en POST /api/ordenes-medicas/generar/"
                    if requiere_examen
                    else "Cargar documentos de identidad en POST /api/expedientes/"
                ),
                "nota": "Debe completar este paso antes de la emisión final de la póliza.",
            }
        )


# ---------------------------------------------------------------------------
# Recomendador personalizado de planes (IA)
# ---------------------------------------------------------------------------
class RecomendarPlanView(TenantMixin, APIView):
    """
    GET /api/cotizaciones/recomendar/
    Query params: capital=100000&plazo=20&frecuencia=MENSUAL
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        self._get_tenant_or_403()
        try:
            capital = float(request.query_params.get("capital", 0))
            plazo = int(request.query_params.get("plazo", 10))
            frecuencia = request.query_params.get("frecuencia", "MENSUAL")
        except (ValueError, TypeError):
            return Response(
                {
                    "error": "Parámetros inválidos. Usa: ?capital=100000&plazo=20&frecuencia=MENSUAL"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        planes = PlanDeSeguro.objects.filter(estado=True).prefetch_related(
            "clausulas_disponibles"
        )
        sugerencias = recomendar_planes(
            request.user, capital, plazo, frecuencia, planes
        )

        if not sugerencias:
            return Response(
                {
                    "mensaje": "No se encontraron planes que se ajusten a los criterios indicados.",
                    "criterios": {
                        "capital": capital,
                        "plazo": plazo,
                        "frecuencia": frecuencia,
                    },
                }
            )

        return Response(
            {
                "mensaje": f"Se encontraron {len(sugerencias)} plan(es) recomendado(s).",
                "criterios": {
                    "capital": capital,
                    "plazo": plazo,
                    "frecuencia": frecuencia,
                },
                "planes_recomendados": PlanDeSeguroListSerializer(
                    sugerencias, many=True
                ).data,
            }
        )
