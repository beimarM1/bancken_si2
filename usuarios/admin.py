from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario


# Usamos UserAdmin para mantener la interfaz segura de cambio de contraseñas
class CustomUserAdmin(UserAdmin):
    model = Usuario
    # Agregamos nuestros campos personalizados para que se vean en el panel
    fieldsets = UserAdmin.fieldsets + (
        ("Datos Adicionales SegurIA", {"fields": ("ci", "telefono", "direccion")}),
    )


admin.site.register(Usuario, CustomUserAdmin)
