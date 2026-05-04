from django.db import models
from django.contrib.auth import get_user_model
from cotizaciones.models import Cotizacion

Usuario = get_user_model()


class OrdenMedica(models.Model):
    """
    CU11 — Generada automáticamente al aceptar una cotización
    con capital asegurado >= umbral del plan.
    """
    ESTADO_CHOICES = [
        ("PENDIENTE",   "Pendiente de resultados"),
        ("EN_PROCESO",  "En proceso"),
        ("COMPLETADA",  "Completada"),
        ("CANCELADA",   "Cancelada"),
    ]

    cotizacion          = models.OneToOneField(
        Cotizacion, on_delete=models.CASCADE, related_name="orden_medica"
    )
    cliente             = models.ForeignKey(
        Usuario, on_delete=models.CASCADE, related_name="ordenes_medicas"
    )
    # Lista de exámenes requeridos (generada automáticamente según capital/edad)
    examenes_requeridos = models.JSONField(
        default=list,
        help_text="Lista de exámenes médicos requeridos generada automáticamente"
    )
    estado              = models.CharField(max_length=15, choices=ESTADO_CHOICES, default="PENDIENTE")
    fecha_generacion    = models.DateTimeField(auto_now_add=True)
    fecha_limite        = models.DateField(
        null=True, blank=True,
        help_text="Fecha límite para presentar resultados"
    )
    notas_adicionales   = models.TextField(blank=True)

    def __str__(self):
        return f"OM-{self.id:05d} | {self.cliente} | {self.get_estado_display()}"

    class Meta:
        db_table = "orden_medica"
        verbose_name = "Orden Médica"
        verbose_name_plural = "Órdenes Médicas"
        ordering = ["-fecha_generacion"]


class ResultadoMedico(models.Model):
    """
    CU12 — Carga de resultados de exámenes médicos.
    Uno o más resultados por orden.
    """
    orden               = models.ForeignKey(
        OrdenMedica, on_delete=models.CASCADE, related_name="resultados"
    )
    tipo_examen         = models.CharField(max_length=120, help_text="Nombre del examen realizado")
    resultado           = models.TextField(help_text="Descripción / observaciones del resultado")
    archivo             = models.FileField(
        upload_to="resultados_medicos/%Y/%m/",
        null=True, blank=True,
        help_text="Archivo PDF o imagen del resultado"
    )
    es_normal           = models.BooleanField(
        null=True, blank=True,
        help_text="True = resultado normal, False = resultado anormal, None = pendiente evaluación"
    )
    fecha_examen        = models.DateField(null=True, blank=True)
    fecha_carga         = models.DateTimeField(auto_now_add=True)
    cargado_por         = models.ForeignKey(
        Usuario, on_delete=models.SET_NULL, null=True, related_name="resultados_cargados"
    )

    def __str__(self):
        return f"{self.tipo_examen} — {self.orden}"

    class Meta:
        db_table = "resultado_medico"
        verbose_name = "Resultado Médico"
        verbose_name_plural = "Resultados Médicos"
        ordering = ["-fecha_carga"]


class DictamenMedico(models.Model):
    """
    CU12 — Dictamen final emitido por el médico evaluador.
    Uno por orden médica. Influye directamente en la prima y la aceptación del riesgo.
    """
    CONCLUSION_CHOICES = [
        ("APTO",             "Apto"),
        ("APTO_RESERVA",     "Apto con reserva (prima adicional)"),
        ("NO_APTO",          "No apto"),
    ]

    orden               = models.OneToOneField(
        OrdenMedica, on_delete=models.CASCADE, related_name="dictamen"
    )
    medico              = models.ForeignKey(
        Usuario, on_delete=models.SET_NULL, null=True, related_name="dictamenes_emitidos"
    )
    conclusion          = models.CharField(max_length=20, choices=CONCLUSION_CHOICES)
    impacto_prima_pct   = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="Porcentaje adicional a la prima en caso de 'Apto con reserva'"
    )
    observaciones       = models.TextField(blank=True)
    fecha_dictamen      = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Dictamen {self.get_conclusion_display()} — {self.orden}"

    class Meta:
        db_table = "dictamen_medico"
        verbose_name = "Dictamen Médico"
        verbose_name_plural = "Dictámenes Médicos"
