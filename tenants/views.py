from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.utils.text import slugify
from rest_framework import generics
from rest_framework.permissions import IsAdminUser
from .models import Tenant, Plan
from .serializers import TenantSerializer
from datetime import timedelta
from django.utils import timezone


class ListarPlanesView(APIView):
    """
    GET /api/tenants/planes/
    Devuelve la lista de planes disponibles para que el Frontend dibuje
    la pantalla de precios y registro.
    """

    permission_classes = []  # Público, cualquiera puede ver los precios

    def get(self, request):
        planes_disponibles = []

        # Iteramos sobre las opciones de nuestro modelo
        for key, value in Plan.choices:
            # Obtenemos los límites que programaste en get_limites_por_plan
            limites = Tenant.get_limites_por_plan(key)

            # (Opcional) Puedes definir los precios base aquí para mandarlos al front
            precios = {"basico": 150, "pro": 300, "premium": 600}

            planes_disponibles.append(
                {
                    "id": key,  # Ej: "basico" (esto es lo que el front manda en el POST)
                    "nombre": value,  # Ej: "Básico"
                    "precio_mensual": precios.get(key, 0),
                    "limite_usuarios": limites["usuarios"],
                    "limite_clientes": limites["clientes"],
                    "caracteristicas": [
                        f"Hasta {limites['usuarios'] if limites['usuarios'] != -1 else 'ilimitados'} usuarios",
                        f"Gestión de {limites['clientes'] if limites['clientes'] != -1 else 'ilimitados'} clientes",
                        "Soporte estándar"
                        if key == "basico"
                        else "Soporte prioritario 24/7",
                    ],
                }
            )

        return Response(planes_disponibles)


class ListarTodosLosTenantsView(generics.ListAPIView):
    """
    GET /api/tenants/admin/lista/
    Exclusivo para el superusuario (Dueño del SaaS SegurIA).
    Devuelve la lista de TODAS las agencias registradas en el sistema.
    """

    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [IsAdminUser]  # Solo los superusuarios de Django


class RegistroTenantView(APIView):
    """
    POST /api/tenants/registro/
    Registra una nueva agencia y su primer usuario administrador.

    Body:
    {
        "nombre_agencia": "Seguros del Norte",
        "email_admin": "admin@segurosdelnorte.com",
        "password": "segura123",
        "plan": "basico"
    }
    """

    permission_classes = []  # Endpoint público

    def post(self, request):
        nombre = request.data.get("nombre_agencia", "").strip()
        email = request.data.get("email_admin", "").strip()
        password = request.data.get("password", "")
        plan = request.data.get("plan", Plan.BASICO)

        if not nombre or not email or not password:
            return Response(
                {"error": "nombre_agencia, email_admin y password son requeridos."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if plan not in Plan.values:
            return Response(
                {"error": f"Plan inválido. Opciones: {Plan.values}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Generar slug único
        slug_base = slugify(nombre)
        slug = slug_base
        contador = 1
        while Tenant.objects.filter(slug=slug).exists():
            slug = f"{slug_base}-{contador}"
            contador += 1

        # Obtener límites según el plan
        limites = Tenant.get_limites_por_plan(plan)

        # Crear el Tenant
        tenant = Tenant.objects.create(
            nombre=nombre,
            slug=slug,
            plan=plan,
            limite_usuarios=limites["usuarios"],
            limite_clientes=limites["clientes"],
        )

        # Crear el usuario administrador de la agencia
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Group

        Usuario = get_user_model()

        if Usuario.objects.filter(email=email).exists():
            tenant.delete()
            return Response(
                {"error": "Ya existe un usuario con ese email."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        admin_user = Usuario.objects.create_user(
            email=email,
            username=email,
            password=password,
            is_staff=False,
            tenant=tenant,
        )

        grupo_admin, _ = Group.objects.get_or_create(name="AdminAgencia")
        admin_user.groups.add(grupo_admin)

        return Response(
            {
                "mensaje": f"Agencia '{nombre}' creada exitosamente.",
                "tenant_id": str(tenant.id),
                "slug": tenant.slug,
                "subdominio": f"{tenant.slug}.seguria.com",
                "plan": tenant.get_plan_display(),
            },
            status=status.HTTP_201_CREATED,
        )


class TenantInfoView(APIView):
    """
    GET /api/tenants/info/
    Devuelve la información del tenant actual (para el Frontend).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        tenant = getattr(request, "tenant", None)
        if not tenant:
            return Response(
                {"error": "No estás dentro de ninguna agencia."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Calculamos cuántos días de prueba le quedan
        dias_restantes = 0
        if not tenant.suscripcion_activa:
            limite_prueba = tenant.creado_en + timedelta(days=tenant.dias_prueba)
            dias_restantes = (limite_prueba - timezone.now()).days
            dias_restantes = max(
                0, dias_restantes
            )  # Evitamos números negativos si ya se venció

        return Response(
            {
                "id": str(tenant.id),
                "nombre": tenant.nombre,
                "slug": tenant.slug,
                "plan": tenant.get_plan_display(),
                "suscripcion_activa": tenant.suscripcion_activa,
                "suscripcion_vence": tenant.suscripcion_vence,
                "limite_usuarios": tenant.limite_usuarios,
                "limite_clientes": tenant.limite_clientes,
                # --- NUEVOS CAMPOS PARA EL FRONTEND ---
                "tiene_acceso_valido": tenant.tiene_acceso(),  # El nuevo método que creamos
                "dias_prueba_totales": tenant.dias_prueba,  # Lo que pusiste en el Admin
                "dias_restantes_prueba": dias_restantes,  # Para la barra de advertencia
            }
        )
