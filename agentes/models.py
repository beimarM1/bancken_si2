from django.db import models
from django.conf import settings


class Agente(models.Model):
    # La relación 1 a 1 garantiza que un usuario solo tenga un perfil de agente
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil_agente"
    )
    codigo_licencia = models.CharField(max_length=50, unique=True)
    fecha_ingreso = models.DateField()
    nivel = models.CharField(max_length=50, default="Junior")
    comision_base_porcentaje = models.DecimalField(max_digits=5, decimal_places=2)
    sucursal = models.CharField(max_length=100, blank=True, null=True)
    estado_activo = models.BooleanField(default=True)

    class Meta:
        db_table = "agente"
        verbose_name = "Agente"
        verbose_name_plural = "Agentes"

    def __str__(self):
        return f"{self.codigo_licencia} - {self.usuario.first_name} {self.usuario.last_name}"
