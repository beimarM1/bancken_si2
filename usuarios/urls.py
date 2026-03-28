from django.urls import path, include
from rest_framework.routers import DefaultRouter

# 1. Importamos TODAS las vistas desde views.py
from .views import (
    RolViewSet, 
    PermisoViewSet, 
    LoginView,     
    RegisterView,  
    LogoutView,
    # 👇 Agregamos las vistas de recuperación de contraseña y las pendientes
    PasswordResetRequestView,
    PasswordResetConfirmView,
    AsignarRolView,
    UserProfileView,
    UpdateFCMTokenView
)

# 2. Importamos los ViewSets adicionales (Asegúrate de haber creado estos archivos vacíos como vimos antes)
##from .viewsets import UsuarioViewSet
##from .clientes_viewset import ClienteViewSet

# 3. Registramos todas las rutas automáticas en el router
router = DefaultRouter()
router.register(r"roles", RolViewSet, basename="roles")
router.register(r"permisos", PermisoViewSet, basename="permisos")
##router.register(r"usuarios", UsuarioViewSet, basename="usuarios") # Para tu CRUD de usuarios
##router.register(r"clientes", ClienteViewSet, basename="clientes") # Para tu CRUD de clientes

# 4. Mapeamos las rutas manuales
urlpatterns = [
    # Rutas generadas por el router (roles, permisos, usuarios, clientes)
    path("", include(router.urls)),
    
    # Rutas de Autenticación
    path("login/", LoginView.as_view(), name="login"),
    path("registro/", RegisterView.as_view(), name="registro"),
    path("logout/", LogoutView.as_view(), name="logout"),
    
    # Rutas de Recuperación de Contraseña
    path("password-reset-request/", PasswordResetRequestView.as_view(), name="password-reset-request"),
    path("password-reset-confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
    
    # Otras rutas del sistema
    path("asignar-rol/", AsignarRolView.as_view(), name="asignar-rol"),
    path("perfil/", UserProfileView.as_view(), name="perfil"),
    path("update-token/", UpdateFCMTokenView.as_view(), name="update-token"),
]