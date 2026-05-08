from django.db import models
from tipo_de_seguro.models import TipoSeguro
from tenants.models import TenantModel  # Multi-Tenant SaaS


class PlanDeSeguro(TenantModel):
    TIPO_PLAN_CHOICES = [
        ("TEMPORAL",   "Vida Temporal"),
        ("ENTERA",     "Vida Entera"),
        ("MIXTO",      "Mixto (Protección + Ahorro)"),
        ("INVERSION",  "Inversión"),
        ("EDUCATIVO",  "Educativo"),
    ]

    FRECUENCIA_CHOICES = [
        ("MENSUAL",      "Mensual"),
        ("TRIMESTRAL",   "Trimestral"),
        ("SEMESTRAL",    "Semestral"),
        ("ANUAL",        "Anual"),
    ]

    nombre              = models.CharField(max_length=120, unique=True)
    tipo_plan           = models.CharField(max_length=20, choices=TIPO_PLAN_CHOICES)
    tipo_seguro         = models.ForeignKey(
        TipoSeguro, on_delete=models.PROTECT, related_name="planes"
    )
    descripcion         = models.TextField(blank=True)

    # --- Parámetros actuariales ---
    capital_minimo      = models.DecimalField(
        max_digits=14, decimal_places=2,
        help_text="Capital asegurado mínimo en USD"
    )
    capital_maximo      = models.DecimalField(
        max_digits=14, decimal_places=2,
        help_text="Capital asegurado máximo en USD"
    )
    plazo_minimo_anios  = models.PositiveIntegerField(default=5)
    plazo_maximo_anios  = models.PositiveIntegerField(default=30)

    # Tasa base por cada 1,000 USD de capital asegurado (por año)
    tasa_base           = models.DecimalField(
        max_digits=7, decimal_places=4,
        help_text="Prima por cada 1,000 USD de capital (anual). Ej: 3.5000 = 3.5‰"
    )

    # Frecuencias de pago permitidas (se almacena como lista CSV, ej: "MENSUAL,ANUAL")
    frecuencias_permitidas = models.CharField(
        max_length=80,
        default="MENSUAL,TRIMESTRAL,SEMESTRAL,ANUAL",
        help_text="Frecuencias de pago separadas por coma"
    )

    # Edad permitida del asegurado
    edad_minima         = models.PositiveIntegerField(default=18)
    edad_maxima         = models.PositiveIntegerField(default=65)

    # Umbral de capital a partir del cual se requiere examen médico
    umbral_examen_medico = models.DecimalField(
        max_digits=14, decimal_places=2, default=50000,
        help_text="Capital mínimo para requerir examen médico (USD)"
    )

    estado              = models.BooleanField(default=True, help_text="True = activo, False = descontinuado")
    creado_en           = models.DateTimeField(auto_now_add=True)
    actualizado_en      = models.DateTimeField(auto_now=True)

    def get_frecuencias_list(self):
        """Devuelve las frecuencias permitidas como lista Python."""
        return [f.strip() for f in self.frecuencias_permitidas.split(",")]

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_plan_display()})"

    class Meta:
        db_table = "plan_seguro"
        verbose_name = "Plan de Seguro"
        verbose_name_plural = "Planes de Seguro"
        ordering = ["nombre"]


class ClausulaAdicional(models.Model):
    TIPO_CHOICES = [
        ("INVALIDEZ",  "Invalidez Total y Permanente"),
        ("CRITICA",    "Enfermedades Críticas"),
        ("ACCIDENTE",  "Accidente Personal"),
        ("EXONERACION","Exoneración de Primas"),
        ("OTRO",       "Otro"),
    ]

    nombre              = models.CharField(max_length=100, unique=True)
    tipo                = models.CharField(max_length=20, choices=TIPO_CHOICES)
    descripcion         = models.TextField(blank=True)
    # Porcentaje adicional sobre la prima base. Ej: 5.00 = 5% más
    sobrecargo_porcentaje = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="Porcentaje adicional sobre la prima base"
    )
    planes              = models.ManyToManyField(
        PlanDeSeguro, blank=True, related_name="clausulas_disponibles"
    )
    activa              = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"

    class Meta:
        db_table = "clausula_adicional"
        verbose_name = "Cláusula Adicional"
        verbose_name_plural = "Cláusulas Adicionales"
