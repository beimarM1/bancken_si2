from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    # AbstractUser ya incluye: username, first_name, last_name, email, password, is_active, etc.

    # Hacemos que el email sea único y obligatorio
    email = models.EmailField("correo electrónico", unique=True)

    # Campos personalizados según tu RF1
    ci = models.CharField("cédula de identidad", max_length=20, unique=True)
    telefono = models.CharField("teléfono", max_length=20, blank=True, null=True)
    direccion = models.TextField("dirección", blank=True, null=True)

    # Le decimos a Django que usaremos el email para iniciar sesión en lugar del username clásico
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "ci", "first_name", "last_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.email}"
