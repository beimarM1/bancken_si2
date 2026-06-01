from django.db import models
from django.contrib.auth import get_user_model
from planes_de_seguro.models import PlanDeSeguro, ClausulaAdicional
from tenants.models import TenantModel  # Multi-Tenant SaaS

Usuario = get_user_model()


class Cotizacion(TenantModel):
    """
    CU10 — Motor de cotización (prima actuarial).
    CU13 — Evaluación de nivel de riesgo con IA (scoring).
    """

    FRECUENCIA_CHOICES = [



        
        ("MENSUAL", "Mensual"),
        ("TRIMESTRAL", "Trimestral"),
        ("SEMESTRAL", "Semestral"),
        ("ANUAL", "Anual"),
    ]

    NIVEL_RIESGO_CHOICES = [
        ("BAJO", "Bajo"),
        ("NORMAL", "Normal"),
        ("MODERADO", "Moderado"),
        ("ALTO", "Alto"),
        ("RECHAZADO", "Rechazado"),
    ]

    ESTADO_CHOICES = [
        ("PENDIENTE", "Pendiente"),
        ("ACEPTADA", "Aceptada"),
        ("EXPIRADA", "Expirada"),
        ("RECHAZADA", "Rechazada"),
    ]

    # --- Datos base de la cotización ---
    cliente = models.ForeignKey(
        Usuario, on_delete=models.CASCADE, related_name="cotizaciones"
    )
    plan = models.ForeignKey(
        PlanDeSeguro, on_delete=models.PROTECT, related_name="cotizaciones"
    )
    clausulas_adicionales = models.ManyToManyField(
        ClausulaAdicional, blank=True, related_name="cotizaciones"
    )

    capital_asegurado = models.DecimalField(
        max_digits=14, decimal_places=2, help_text="Capital asegurado solicitado en USD"
    )
    plazo_anios = models.PositiveIntegerField(help_text="Plazo de vigencia en años")
    frecuencia_pago = models.CharField(
        max_length=15, choices=FRECUENCIA_CHOICES, default="MENSUAL"
    )

    # --- Cuestionario extendido de salud (CU13) ---
    peso_kg = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Peso del asegurado en kg",
    )
    altura_cm = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Altura del asegurado en cm",
    )
    tiene_diabetes = models.BooleanField(default=False)
    tiene_hipertension = models.BooleanField(default=False)
    tiene_enfermedad_cardiaca = models.BooleanField(default=False)
    tiene_cancer_historial = models.BooleanField(default=False)
    tiene_enfermedad_respiratoria = models.BooleanField(default=False)
    otras_enfermedades = models.TextField(
        blank=True, help_text="Descripción de otras enfermedades preexistentes"
    )
    consume_alcohol_frecuente = models.BooleanField(default=False)
    practica_deportes_riesgo = models.BooleanField(
        default=False, help_text="Deportes extremos: paracaidismo, alpinismo, etc."
    )

    # --- Resultado del motor actuarial (CU10) ---
    prima_base_anual = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Prima pura calculada sin ajustes",
    )
    prima_ajustada_anual = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Prima final después del ajuste por riesgo",
    )
    prima_por_frecuencia = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Prima según la frecuencia de pago elegida",
    )

    # --- Resultado del scoring IA (CU13) ---
    score_riesgo = models.IntegerField(
        null=True,
        blank=True,
        help_text="Score de riesgo 0-100. A mayor puntaje, mayor riesgo.",
    )
    nivel_riesgo = models.CharField(
        max_length=15, choices=NIVEL_RIESGO_CHOICES, null=True, blank=True
    )
    detalle_riesgo = models.JSONField(
        default=dict,
        blank=True,
        help_text="Desglose de factores que influyeron en el scoring",
    )
    # --- Resultado del dictamen médico (CU12) ---
    recargo_medico_aplicado = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Recargo extra definido por el dictamen médico (%)",
    )
    # --- Estado y fechas ---
    estado = models.CharField(
        max_length=15, choices=ESTADO_CHOICES, default="PENDIENTE"
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_expiracion = models.DateTimeField(null=True, blank=True)
    notas = models.TextField(blank=True)

    def __str__(self):
        return f"COT-{self.id:05d} | {self.cliente} | {self.plan} | {self.get_estado_display()}"

    class Meta:
        db_table = "cotizacion"
        verbose_name = "Cotización"
        verbose_name_plural = "Cotizaciones"
        ordering = ["-fecha_creacion"]
