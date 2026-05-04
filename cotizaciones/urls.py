from django.urls import path
from .views import (
    CalcularCotizacionView,
    CotizacionListView,
    CotizacionDetailView,
    AceptarCotizacionView,
    RecomendarPlanView,
)

urlpatterns = [
    path("cotizaciones/calcular/",         CalcularCotizacionView.as_view(),  name="cotizacion-calcular"),
    path("cotizaciones/recomendar/",        RecomendarPlanView.as_view(),      name="cotizacion-recomendar"),
    path("cotizaciones/",                   CotizacionListView.as_view(),      name="cotizacion-list"),
    path("cotizaciones/<int:pk>/",          CotizacionDetailView.as_view(),    name="cotizacion-detail"),
    path("cotizaciones/<int:pk>/aceptar/",  AceptarCotizacionView.as_view(),   name="cotizacion-aceptar"),
]
