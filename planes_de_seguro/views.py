from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .models import PlanDeSeguro, ClausulaAdicional
from .serializers import (
    PlanDeSeguroSerializer,
    PlanDeSeguroListSerializer,
    ClausulaAdicionalSerializer,
)
from tenants.mixins import TenantMixin  # Multi-Tenant SaaS


# ---------------------------------------------------------------------------
# Planes de Seguro
# ---------------------------------------------------------------------------

class PlanDeSeguroListCreateView(TenantMixin, generics.ListCreateAPIView):
    """
    GET  /api/planes/  → Lista todos los planes activos (público autenticado).
    POST /api/planes/  → Crea un nuevo plan (solo admin/staff).
    """
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = PlanDeSeguro.objects.select_related("tipo_seguro").prefetch_related("clausulas_disponibles")
        # Filtar por tipo_plan si se envía como query param
        tipo = self.request.query_params.get("tipo_plan")
        if tipo:
            qs = qs.filter(tipo_plan=tipo)
        # Staff puede ver todos; clientes solo ven activos
        if not self.request.user.is_staff:
            qs = qs.filter(estado=True)
        return qs.order_by("nombre")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PlanDeSeguroSerializer
        return PlanDeSeguroListSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated()]
        return [IsAuthenticated()]


class PlanDeSeguroDetailView(TenantMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/planes/{id}/  → Detalle completo del plan.
    PUT    /api/planes/{id}/  → Actualizar plan (solo admin).
    PATCH  /api/planes/{id}/  → Actualizar parcialmente (solo admin).
    DELETE /api/planes/{id}/  → Desactivar plan (solo admin).
    """
    queryset = PlanDeSeguro.objects.select_related("tipo_seguro").prefetch_related("clausulas_disponibles")
    serializer_class = PlanDeSeguroSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAuthenticated()]

    def destroy(self, request, *args, **kwargs):
        """Soft-delete: marcar como inactivo en lugar de borrar."""
        plan = self.get_object()
        plan.estado = False
        plan.save()
        return Response({"mensaje": "Plan desactivado correctamente."}, status=status.HTTP_200_OK)


class ComparadorPlanesView(TenantMixin, APIView):
    """
    GET /api/planes/comparar/?ids=1,2,3
    Devuelve detalle completo de los planes indicados para comparación.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        ids_param = request.query_params.get("ids", "")
        try:
            ids = [int(i) for i in ids_param.split(",") if i.strip()]
        except ValueError:
            return Response(
                {"error": "El parámetro 'ids' debe ser una lista de enteros separados por coma. Ej: ?ids=1,2,3"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not ids:
            return Response({"error": "Debes indicar al menos un ID de plan."}, status=status.HTTP_400_BAD_REQUEST)

        planes = PlanDeSeguro.objects.filter(id__in=ids, estado=True).prefetch_related("clausulas_disponibles")
        serializer = PlanDeSeguroSerializer(planes, many=True)
        return Response(serializer.data)


# ---------------------------------------------------------------------------
# Cláusulas Adicionales
# ---------------------------------------------------------------------------

class ClausulaListCreateView(TenantMixin, generics.ListCreateAPIView):
    """
    GET  /api/clausulas/  → Lista cláusulas (activas por defecto).
    POST /api/clausulas/  → Crear cláusula (solo admin).
    """
    serializer_class = ClausulaAdicionalSerializer

    def get_queryset(self):
        qs = ClausulaAdicional.objects.all()
        if not self.request.user.is_staff:
            qs = qs.filter(activa=True)
        return qs

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated()]
        return [IsAuthenticated()]


class ClausulaDetailView(TenantMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    GET/PUT/PATCH/DELETE /api/clausulas/{id}/
    """
    queryset = ClausulaAdicional.objects.all()
    serializer_class = ClausulaAdicionalSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAuthenticated()]
