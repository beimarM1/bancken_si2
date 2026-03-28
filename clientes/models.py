from django.db import models
from django.conf import settings  # Para importar tu modelo Usuario personalizado


class Cliente(models.Model):
    # La conexión mágica: 1 Cliente = 1 Usuario
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil_cliente",
    )

    # Aquí puedes agregar campos que SOLO le importan al cliente (opcional por ahora)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"Cliente: {self.usuario.first_name} {self.usuario.last_name}"

    class Meta:
        db_table = "cliente"
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"
