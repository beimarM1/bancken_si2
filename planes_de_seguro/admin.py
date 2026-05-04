from django.contrib import admin
from .models import PlanDeSeguro, ClausulaAdicional


@admin.register(PlanDeSeguro)
class PlanDeSeguroAdmin(admin.ModelAdmin):
    list_display  = ["nombre", "tipo_plan", "tipo_seguro", "capital_minimo", "capital_maximo", "tasa_base", "estado"]
    list_filter   = ["tipo_plan", "tipo_seguro", "estado"]
    search_fields = ["nombre", "descripcion"]
    filter_horizontal = ["clausulas_disponibles"]


@admin.register(ClausulaAdicional)
class ClausulaAdicionalAdmin(admin.ModelAdmin):
    list_display  = ["nombre", "tipo", "sobrecargo_porcentaje", "activa"]
    list_filter   = ["tipo", "activa"]
    search_fields = ["nombre"]
