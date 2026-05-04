from django.urls import path
from .views import (
    GenerarOrdenMedicaView,
    OrdenMedicaListView,
    OrdenMedicaDetailView,
    CargarResultadoView,
    EmitirDictamenView,
)

urlpatterns = [
    path("ordenes-medicas/generar/",                      GenerarOrdenMedicaView.as_view(), name="orden-generar"),
    path("ordenes-medicas/",                              OrdenMedicaListView.as_view(),    name="orden-list"),
    path("ordenes-medicas/<int:pk>/",                     OrdenMedicaDetailView.as_view(),  name="orden-detail"),
    path("ordenes-medicas/<int:orden_id>/resultados/",    CargarResultadoView.as_view(),    name="orden-resultados"),
    path("ordenes-medicas/<int:orden_id>/dictamen/",      EmitirDictamenView.as_view(),     name="orden-dictamen"),
]
