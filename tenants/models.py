import uuid
import threading
from django.db import models
from datetime import timedelta


# =============================================================================
# HILO LOCAL: Almacena el tenant activo por request
# =============================================================================
_thread_local = threading.local()


def get_current_tenant():
    """
    Helper global. Llámalo desde cualquier parte del código para
    obtener el Tenant activo en el request actual.
    Retorna None si estamos en el admin global o sin contexto de tenant.
    """
    return getattr(_thread_local, "tenant", None)


def set_current_tenant(tenant):
    """Inyecta el tenant en el contexto del hilo actual."""
    _thread_local.tenant = tenant


# =============================================================================
# MODELO: Tenant (La Agencia / Corredora de Seguros)
# =============================================================================
class Plan(models.TextChoices):
    BASICO = "basico", "Básico"
    PRO = "pro", "Pro"
    PREMIUM = "premium", "Premium"


class Tenant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=200, verbose_name="Nombre de la Agencia")
    slug = models.SlugField(
        max_length=100,
        unique=True,
        help_text="Identificador único para subdominio. Ej: 'seguros-del-norte'",
    )
    dominio_personalizado = models.CharField(
        max_length=200,
        unique=True,
        blank=True,
        null=True,
        help_text="Opcional: dominio propio. Ej: 'seguros.miempresa.com'",
    )
    logo = models.ImageField(upload_to="tenants/logos/", null=True, blank=True)

    # --- Suscripción ---
    plan = models.CharField(
        max_length=20,
        choices=Plan.choices,
        default=Plan.BASICO,
        verbose_name="Plan de Suscripción",
    )
    stripe_customer_id = models.CharField(
        max_length=120, blank=True, null=True, verbose_name="Stripe Customer ID"
    )
    stripe_subscription_id = models.CharField(
        max_length=120, blank=True, null=True, verbose_name="Stripe Subscription ID"
    )
    suscripcion_activa = models.BooleanField(
        default=False,  # <-- CAMBIO: Nacen en False porque no han pagado en Stripe
        verbose_name="Suscripción activa",
    )
    suscripcion_vence = models.DateTimeField(
        null=True, blank=True, verbose_name="Vence el"
    )

    # <-- NUEVO CAMPO AGREGADO -->
    dias_prueba = models.IntegerField(
        default=14,
        verbose_name="Días de prueba gratis",
        help_text="Cantidad de días gratis que tiene esta agencia desde su registro.",
    )

    # --- Límites por Plan ---
    limite_usuarios = models.IntegerField(
        default=3, help_text="-1 = Sin límite. Básico=3, Pro=10, Premium=-1"
    )
    limite_clientes = models.IntegerField(
        default=100, help_text="-1 = Sin límite. Básico=100, Pro=1000, Premium=-1"
    )

    # --- Auditoría ---
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    activo = models.BooleanField(default=True, verbose_name="Activo")

    class Meta:
        verbose_name = "Tenant (Agencia)"
        verbose_name_plural = "Tenants (Agencias)"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} [{self.get_plan_display()}]"

    # <-- CAMBIO CRÍTICO: Nueva lógica de acceso híbrido (Pago + Prueba Gratis) -->
    def tiene_acceso(self):
        from django.utils import timezone

        ahora = timezone.now()

        # 1. Si ya pagaron la suscripción en Stripe
        if self.suscripcion_activa:
            if self.suscripcion_vence and self.suscripcion_vence < ahora:
                return False  # Pagó, pero ya se le venció el mes
            return True  # Pagó y está vigente

        # 2. Si NO han pagado, verificamos si están en sus 14 días de prueba gratis
        ## limite_prueba = self.creado_en + timedelta(days=14)

        limite_prueba = self.creado_en + timedelta(days=self.dias_prueba)
        if ahora <= limite_prueba:
            return True  # Están dentro de los 14 días gratis

        # 3. No han pagado y ya pasaron más de 14 días desde su registro
        return False

    @classmethod
    def get_limites_por_plan(cls, plan):
        """Retorna los límites estándar según el plan."""
        LIMITES = {
            Plan.BASICO: {"usuarios": 3, "clientes": 100},
            Plan.PRO: {"usuarios": 10, "clientes": 1000},
            Plan.PREMIUM: {"usuarios": -1, "clientes": -1},
        }
        return LIMITES.get(plan, LIMITES[Plan.BASICO])


# =============================================================================
# MANAGER: Filtra automáticamente por el tenant del request actual
# =============================================================================
class TenantManager(models.Manager):
    """
    Manager que inyecta automáticamente el filtro del tenant activo
    en TODOS los querysets. Reemplaza al Manager por defecto en TenantModel.
    """

    def get_queryset(self):
        qs = super().get_queryset()
        tenant = get_current_tenant()
        if tenant is not None:
            return qs.filter(tenant=tenant)
        return qs  # Admin global o sin contexto: sin filtro


# =============================================================================
# MODELO ABSTRACTO: Base para todos los modelos de negocio
# =============================================================================
class TenantModel(models.Model):
    """
    Clase abstracta. Héredala en TODOS los modelos de negocio:
    Cliente, Poliza, Cotizacion, OrdenMedica, PlanDeSeguro, etc.

    Uso:
        class MiModelo(TenantModel):
            ...
    """

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_set",
        db_index=True,
        null=True,  # null=True durante la migración inicial
        blank=True,
        verbose_name="Agencia",
    )

    objects = TenantManager()  # Filtrado automático por tenant
    all_objects = models.Manager()  # Sin filtro (para admin/superusuario)

    class Meta:
        abstract = True
