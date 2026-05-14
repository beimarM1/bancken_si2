from django.urls import path
from .views import RegistroTenantView, TenantInfoView, ListarPlanesView, ListarTodosLosTenantsView
from .stripe_views import CreateCheckoutSessionView, VerificarPagoView

urlpatterns = [
    path("registro/", RegistroTenantView.as_view(), name="tenant_registro"),
    path("info/", TenantInfoView.as_view(), name="tenant_info"),
    path(
        "crear-checkout-session/",
        CreateCheckoutSessionView.as_view(),
        name="crear_checkout_session",
    ),
    path("verificar-pago/", VerificarPagoView.as_view(), name="verificar_pago"),
    path("planes/", ListarPlanesView.as_view(), name="tenant_planes"),
    path("admin/lista/", ListarTodosLosTenantsView.as_view(), name="admin_tenants_lista"),
]
