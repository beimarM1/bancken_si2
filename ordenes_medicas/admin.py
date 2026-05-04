from django.contrib import admin
from .models import OrdenMedica, ResultadoMedico, DictamenMedico


@admin.register(OrdenMedica)
class OrdenMedicaAdmin(admin.ModelAdmin):
    list_display  = ["id", "cliente", "cotizacion", "estado", "fecha_generacion", "fecha_limite"]
    list_filter   = ["estado"]
    search_fields = ["cliente__email", "cliente__first_name", "cliente__last_name"]
    readonly_fields = ["fecha_generacion", "examenes_requeridos"]


@admin.register(ResultadoMedico)
class ResultadoMedicoAdmin(admin.ModelAdmin):
    list_display  = ["id", "orden", "tipo_examen", "es_normal", "fecha_carga", "cargado_por"]
    list_filter   = ["es_normal"]
    search_fields = ["tipo_examen", "orden__cliente__email"]
    readonly_fields = ["fecha_carga"]


@admin.register(DictamenMedico)
class DictamenMedicoAdmin(admin.ModelAdmin):
    list_display  = ["id", "orden", "medico", "conclusion", "impacto_prima_pct", "fecha_dictamen"]
    list_filter   = ["conclusion"]
    readonly_fields = ["fecha_dictamen"]
