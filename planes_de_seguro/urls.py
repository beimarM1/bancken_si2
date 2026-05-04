from django.urls import path
from .views import (
    PlanDeSeguroListCreateView,
    PlanDeSeguroDetailView,
    ComparadorPlanesView,
    ClausulaListCreateView,
    ClausulaDetailView,
)

urlpatterns = [
    # Planes
    path("planes/",              PlanDeSeguroListCreateView.as_view(), name="plan-list-create"),
    path("planes/comparar/",     ComparadorPlanesView.as_view(),       name="plan-comparar"),
    path("planes/<int:pk>/",     PlanDeSeguroDetailView.as_view(),     name="plan-detail"),

    # Cláusulas Adicionales
    path("clausulas/",           ClausulaListCreateView.as_view(),     name="clausula-list-create"),
    path("clausulas/<int:pk>/",  ClausulaDetailView.as_view(),         name="clausula-detail"),
]
