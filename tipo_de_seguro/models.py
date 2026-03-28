from django.db import models

class TipoSeguro(models.Model):
    codigo_interno = models.CharField(max_length=10, unique=True) # Ej: 'VIDA', 'VEH', 'SALUD'
    nombre = models.CharField(max_length=50, unique=True)
    descripcion = models.TextField(blank=True, null=True)
    estado = models.BooleanField(default=True) # TRUE = Se comercializa actualmente, FALSE = Descontinuado
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.codigo_interno} - {self.nombre}"

    class Meta:
        db_table = 'tiposeguro'
        verbose_name = 'Tipo de Seguro'
        verbose_name_plural = 'Tipos de Seguro'
