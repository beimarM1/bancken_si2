"""from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import status
from rest_framework import viewsets
from django.contrib.auth.models import Group, Permission
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .serializers import RolSerializer, PermisoSerializer

# 1. Agrega esta línea para que Python reconozca TokenObtainPairView
from rest_framework_simplejwt.views import TokenObtainPairView

# 2. Asegúrate de importar tu serializador personalizado (si lo guardaste en serializers.py)
from .serializers import CustomTokenObtainPairSerializer


class LogoutView(APIView):
    # Solo usuarios autenticados pueden cerrar sesión
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        try:
            # Recibimos el token desde React o Flutter
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)

            # Lo mandamos a la lista negra (Blacklist) en la base de datos
            token.blacklist()

            return Response(
                {"mensaje": "Sesión cerrada exitosamente."},
                status=status.HTTP_205_RESET_CONTENT,
            )
        except Exception as e:
            return Response(
                {"error": "Token inválido o ya ha expirado."},
                status=status.HTTP_400_BAD_REQUEST,
            )


# API de Solo Lectura para obtener el catálogo de permisos
class PermisoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Permission.objects.all()
    serializer_class = PermisoSerializer
    permission_classes = [IsAuthenticated]  # Solo usuarios logueados pueden verlos


# API CRUD completo para la Gestión de Roles
class RolViewSet(viewsets.ModelViewSet):
    queryset = Group.objects.prefetch_related("permissions").all()
    serializer_class = RolSerializer

    # OJO AQUÍ: ¡Seguridad vital! Solo el Administrador puede crear, editar o borrar roles.
    # IsAdminUser verifica que el usuario tenga el flag 'is_staff' o puedes usar tus propios permisos.
    permission_classes = [IsAdminUser]


class CustomLoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
"""

from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.conf import settings
from rest_framework import generics, status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.models import Group, Permission

# Asegúrate de importar tus modelos y serializadores
from .models import Usuario
from .serializers import (
    RegistroSerializer,
    CustomTokenObtainPairSerializer,
    RolSerializer,
    PermisoSerializer,
)

# ==========================================
# 1. CORE AUTENTICACIÓN
# ==========================================


class LoginView(TokenObtainPairView):
    """Vista para iniciar sesión y devolver tokens + datos del usuario"""

    serializer_class = CustomTokenObtainPairSerializer


class RegisterView(generics.CreateAPIView):
    """Vista para registrar un nuevo usuario"""

    queryset = Usuario.objects.all()
    permission_classes = (AllowAny,)
    serializer_class = RegistroSerializer


class LogoutView(APIView):
    """Vista para cerrar sesión invalidando el token"""

    permission_classes = (IsAuthenticated,)

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(
                {"mensaje": "Sesión cerrada exitosamente."},
                status=status.HTTP_205_RESET_CONTENT,
            )
        except Exception as e:
            return Response(
                {"error": "Token inválido."}, status=status.HTTP_400_BAD_REQUEST
            )


# ==========================================
# 2. GESTIÓN DE ROLES Y PERMISOS (RBAC)
# ==========================================


class PermisoViewSet(viewsets.ReadOnlyModelViewSet):
    """API de Solo Lectura para obtener el catálogo de permisos"""

    queryset = Permission.objects.all()
    serializer_class = PermisoSerializer
    permission_classes = [IsAuthenticated]


class RolViewSet(viewsets.ModelViewSet):
    """API CRUD completo para la Gestión de Roles"""

    queryset = Group.objects.prefetch_related("permissions").all()
    serializer_class = RolSerializer
    permission_classes = [IsAdminUser]



class PasswordResetRequestView(APIView):
    """Paso 1: El usuario envía su correo y le mandamos el enlace"""

    permission_classes = (AllowAny,)

    def post(self, request):
        email = request.data.get("email")
        if not email:
            return Response(
                {"error": "El correo electrónico es obligatorio."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Buscamos al usuario en la base de datos
        user = Usuario.objects.filter(email=email).first()

        if user:
            # Encriptamos el ID del usuario para mandarlo en la URL (uidb64)
            uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
            # Generamos el token de un solo uso
            token = default_token_generator.make_token(user)

            # Armamos el enlace que apuntará a tu FRONTEND (React o Flutter)
            # Nota: Cambia el localhost:3000 por la URL real de tu frontend cuando lo tengas
            reset_link = (
                f"http://localhost:3000/restablecer-password?uid={uidb64}&token={token}"
            )

            # Enviamos el correo electrónico
            send_mail(
                subject="Recuperación de contraseña - SegurIA",
                message=f"Hola {user.first_name},\n\nHaz clic en el siguiente enlace para restablecer tu contraseña:\n\n{reset_link}\n\nSi no solicitaste esto, ignora este mensaje.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

        # Por seguridad, siempre devolvemos el mismo mensaje, exista o no el correo.
        # Así evitamos que atacantes usen la API para adivinar qué correos están registrados.
        return Response(
            {
                "mensaje": "Si el correo está registrado, se ha enviado un enlace de recuperación."
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    """Paso 2: El frontend nos envía el token y la nueva contraseña para guardarla"""

    permission_classes = (AllowAny,)

    def post(self, request):
        uidb64 = request.data.get("uid")
        token = request.data.get("token")
        new_password = request.data.get("new_password")

        if not uidb64 or not token or not new_password:
            return Response(
                {"error": "Faltan datos requeridos (uid, token o new_password)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Desencriptamos el ID para saber qué usuario es
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = Usuario.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, Usuario.DoesNotExist):
            user = None

        # Verificamos que el usuario exista y que el token sea válido para ese usuario
        if user is not None and default_token_generator.check_token(user, token):
            # Usamos set_password para que encripte la nueva clave correctamente
            user.set_password(new_password)
            user.save()
            return Response(
                {"mensaje": "Contraseña actualizada exitosamente."},
                status=status.HTTP_200_OK,
            )
        else:
            return Response(
                {"error": "El enlace de recuperación es inválido o ya ha expirado."},
                status=status.HTTP_400_BAD_REQUEST,
            )

# ==========================================
# 3. RUTAS PENDIENTES (Esqueletos)
# ==========================================


class AsignarRolView(APIView):
    permission_classes = (IsAdminUser,)  # Solo un admin debería poder asignar roles

    def post(self, request):
        return Response({"mensaje": "Lógica de asignar rol pendiente"})


class UserProfileView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        return Response({"mensaje": "Lógica de ver perfil pendiente"})

    def put(self, request):
        return Response({"mensaje": "Lógica de editar perfil pendiente"})


class UpdateFCMTokenView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        return Response(
            {
                "mensaje": "Lógica de guardar token de notificaciones de Flutter pendiente"
            }
        )
