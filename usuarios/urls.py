from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    RolViewSet,
    PermisoViewSet,
    LoginView,
    RegisterView,
    LogoutView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    AsignarRolView,
    UserProfileView,
    UpdateFCMTokenView,
    UsuarioViewSet
)


router = DefaultRouter()
router.register(r"roles", RolViewSet, basename="roles")
router.register(r"permisos", PermisoViewSet, basename="permisos")
router.register(r"usuarios", UsuarioViewSet, basename="usuarios")

# 4. Mapeamos las rutas manuales
urlpatterns = [
    # Rutas generadas por el router (roles, permisos, usuarios, clientes)
    path("", include(router.urls)),
    # Rutas de Autenticación
    path("login/", LoginView.as_view(), name="login"),
    path("registro/", RegisterView.as_view(), name="registro"),
    path("logout/", LogoutView.as_view(), name="logout"),
    # Rutas de Recuperación de Contraseña
    path(
        "password-reset-request/",
        PasswordResetRequestView.as_view(),
        name="password-reset-request",
    ),
    path(
        "password-reset-confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    # Otras rutas del sistema
    path("asignar-rol/", AsignarRolView.as_view(), name="asignar-rol"),
    path("perfil/", UserProfileView.as_view(), name="perfil"),
    path("update-token/", UpdateFCMTokenView.as_view(), name="update-token"),
]
