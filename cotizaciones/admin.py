from django.contrib import admin
from .models import Cotizacion


@admin.register(Cotizacion)
class CotizacionAdmin(admin.ModelAdmin):
    list_display  = ["id", "cliente", "plan", "capital_asegurado", "score_riesgo", "nivel_riesgo", "prima_ajustada_anual", "estado", "fecha_creacion"]
    list_filter   = ["estado", "nivel_riesgo", "frecuencia_pago", "plan"]
    search_fields = ["cliente__email", "cliente__first_name", "cliente__last_name", "plan__nombre"]
    readonly_fields = [
        "prima_base_anual", "prima_ajustada_anual", "prima_por_frecuencia",
        "score_riesgo", "nivel_riesgo", "detalle_riesgo",
        "fecha_creacion", "fecha"
        ""
        ""
        ""
        ""
        "expiracion",
    ]
    filter_horizontal = ["clausulas_adicionales"]
