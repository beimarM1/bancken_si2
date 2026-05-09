from django.db import models
from cotizaciones.models import Cotizacion
from django.core.exceptions import ValidationError
from django.db.models import Sum
from tenants.models import TenantModel  # Multi-Tenant SaaS
from django.utils import timezone


class TutorLegal(models.Model):
    nombre_completo = models.CharField(max_length=150)
    documento_identidad = models.CharField(max_length=20, unique=True)
    fecha_nacimiento = models.DateField()
    telefono = models.CharField(max_length=20)
    direccion = models.TextField()
    fecha_registro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nombre_completo} - CI: {self.documento_identidad}"


# ---------------------------------------------------------
# 2. TABLA: PÓLIZA DE SEGURO (Optimizada para tu sistema)
# ---------------------------------------------------------
class Poliza(TenantModel):
    """
    Gestionar póliza / Renovación de póliza.
    La póliza es el contrato final que nace de una Cotización aprobada.
    """

    ESTADOS_POLIZA = [
        ("ACTIVA", "Vigente / Activa"),
        ("SUSPENDIDA", "Suspendida (Falta de pago)"),
        ("VENCIDA", "Vencida"),
        ("RENOVADA", "Renovada"),
        ("CANCELADA", "Cancelada"),
    ]

    # ¡LA CONEXIÓN MAESTRA! Una póliza viene de una única cotización.
    # A través de esto tienes acceso al cliente, plan, cláusulas, IA y frecuencias.
    cotizacion = models.OneToOneField(
        Cotizacion, on_delete=models.PROTECT, related_name="poliza_emitida"
    )

    numero_poliza = models.CharField(max_length=50, unique=True)
    estado = models.CharField(max_length=20, choices=ESTADOS_POLIZA, default="ACTIVA")

    # Fechas del contrato
    fecha_emision = models.DateTimeField(auto_now_add=True)
    fecha_inicio_vigencia = models.DateField(help_text="Día que inicia la cobertura")
    fecha_vencimiento = models.DateField(help_text="Día que termina la cobertura")

    # Prima Final a cobrar.
    # ¿Por qué no usar la de cotización? Porque si el Dictamen Médico dijo "APTO_RESERVA",
    # el médico le sumó un porcentaje (impacto_prima_pct) y el costo final cambia.
    prima_final_facturada = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Prima final a cobrar en cada periodo (incluye recargos médicos si los hay)",
    )

    def __str__(self):
        return f"Póliza {self.numero_poliza} - {self.cotizacion.cliente}"

    class Meta:
        db_table = "poliza_seguro"
        verbose_name = "Póliza de Seguro"
        verbose_name_plural = "Pólizas de Seguro"


# ---------------------------------------------------------
# 2. TABLA: BENEFICIARIO (Optimizada para tu sistema)
# ---------------------------------------------------------


class Beneficiario(models.Model):
    poliza = models.ForeignKey(
        Poliza, on_delete=models.CASCADE, related_name="beneficiarios"
    )
    tutor_legal = models.ForeignKey(
        TutorLegal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Requerido solo si el beneficiario es menor de edad.",
    )

    nombre_completo = models.CharField(max_length=150)
    documento_identidad = models.CharField(max_length=20, null=True, blank=True)
    fecha_nacimiento = models.DateField()
    parentesco = models.CharField(max_length=50)
    porcentaje_asignado = models.DecimalField(max_digits=5, decimal_places=2)

    def clean(self):
        # 1. Obtenemos cuánto suman los beneficiarios actuales de ESTA póliza
        # (excluimos al beneficiario actual por si lo estamos editando/actualizando)
        suma_actual = (
            Beneficiario.objects.filter(poliza=self.poliza)
            .exclude(pk=self.pk)
            .aggregate(total=Sum("porcentaje_asignado"))["total"]
        )

        # Si no hay ninguno todavía, la suma es 0
        if suma_actual is None:
            suma_actual = 0

        # 2. Calculamos cómo quedaría el total
        nuevo_total = float(suma_actual) + float(self.porcentaje_asignado)

        # 3. Validamos que no se pase de 100
        if nuevo_total > 100:
            espacio_disponible = 100 - float(suma_actual)
            raise ValidationError(
                {
                    "porcentaje_asignado": f"Límite excedido. El porcentaje total no puede superar el 100%. Solo queda {espacio_disponible}% disponible en esta póliza."
                }
            )

    def save(self, *args, **kwargs):
        # Ejecutamos la validación limpia antes de guardar en la BD
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nombre_completo} ({self.porcentaje_asignado}%)"

    class Meta:
        db_table = "beneficiario"
        verbose_name = "Beneficiario"
        verbose_name_plural = "Beneficiarios"


# ---------------------------------------------------------
# 3. TABLA: EXPEDIENTE DE DOCUMENTACIÓN (Estilo Cloudinary / KYC)
# ---------------------------------------------------------
class ExpedienteDocumentacion(models.Model):
    """
    Centraliza todos los documentos requeridos para la cotización y póliza.
    Usa OneToOne para asegurar un solo expediente por solicitud.
    """

    cotizacion = models.OneToOneField(
        Cotizacion, on_delete=models.CASCADE, related_name="expediente"
    )

    # --- URLs de Cloudinary (Obligatorios para KYC) ---
    ci_anverso_url = models.URLField(
        max_length=500, help_text="URL del anverso del carnet de identidad"
    )
    ci_reverso_url = models.URLField(
        max_length=500, help_text="URL del reverso del carnet de identidad"
    )
    domicilio_url = models.URLField(
        max_length=500, help_text="URL del comprobante de domicilio"
    )

    # --- URLs Opcionales / Fases Posteriores ---
    salud_firmada_url = models.URLField(max_length=500, null=True, blank=True)
    respaldo_ingresos_url = models.URLField(max_length=500, null=True, blank=True)
    contrato_firmado_url = models.URLField(max_length=500, null=True, blank=True)

    # --- Flags de control de flujo ---
    validado_por_analista = models.BooleanField(
        default=False,
        help_text="Marcar True cuando un humano revise que las URLs coinciden con el cliente",
    )

    # NUEVO CAMPO
    observaciones_analista = models.TextField(
        blank=True,
        null=True,
        help_text="Notas del analista en caso de rechazo o aclaraciones necesarias.",
    )
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Expediente COT-{self.cotizacion.id} ({self.cotizacion.cliente.email})"

    class Meta:
        db_table = "expediente_documentacion"
        verbose_name = "Expediente de Documentación"
        verbose_name_plural = "Expedientes de Documentación"


# ---------------------------------------------------------
# 4. TABLA: RENOVACIÓN DE PÓLIZA (CU-18)
# ---------------------------------------------------------
class RenovacionPoliza(models.Model):
    """
    CU-18 — Renovación de póliza.
    Registra el historial de solicitudes de renovación sobre una póliza existente.
    Al aprobarse, genera automáticamente una nueva Póliza y marca la original
    con estado 'RENOVADA'.
    """

    ESTADO_RENOVACION = [
        ("PENDIENTE", "Pendiente de revisión"),
        ("APROBADA", "Aprobada — Nueva póliza generada"),
        ("RECHAZADA", "Rechazada"),
    ]

    # --- Relaciones ---
    poliza_original = models.ForeignKey(
        Poliza,
        on_delete=models.PROTECT,
        related_name="renovaciones",
        help_text="Póliza que se desea renovar",
    )
    poliza_nueva = models.OneToOneField(
        Poliza,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="renovacion_origen",
        help_text="Nueva póliza generada al aprobar la renovación",
    )
    agente_tramitador = models.ForeignKey(
        "usuarios.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="renovaciones_gestionadas",
        help_text="Agente o administrador que procesó la renovación",
    )

    # --- Datos de la solicitud ---
    estado = models.CharField(
        max_length=15,
        choices=ESTADO_RENOVACION,
        default="PENDIENTE",
    )
    motivo_solicitud = models.TextField(
        help_text="Razón por la que el cliente solicita la renovación",
    )
    observaciones_analista = models.TextField(
        blank=True,
        null=True,
        help_text="Notas del analista al aprobar o rechazar",
    )

    # --- Condiciones de la nueva póliza ---
    nuevo_plazo_anios = models.PositiveIntegerField(
        default=1,
        help_text="Duración en años de la nueva póliza renovada",
    )
    nueva_prima_facturada = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Prima que se facturará en la nueva póliza (puede incluir ajuste por antigüedad)",
    )
    porcentaje_ajuste_prima = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Porcentaje de ajuste aplicado sobre la prima original al renovar (ej: 5 = +5%)",
    )

    # --- Fechas de control ---
    fecha_solicitud = models.DateTimeField(
        default=timezone.now,
        help_text="Fecha en que se registró la solicitud de renovación",
    )
    fecha_resolucion = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Fecha en que el analista aprobó o rechazó la renovación",
    )

    def __str__(self):
        return (
            f"Renovación #{self.pk} | Póliza {self.poliza_original.numero_poliza} "
            f"| {self.get_estado_display()}"
        )

    class Meta:
        db_table = "renovacion_poliza"
        verbose_name = "Renovación de Póliza"
        verbose_name_plural = "Renovaciones de Póliza"
        ordering = ["-fecha_solicitud"]
