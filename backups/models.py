from django.db import models
from tenants.models import TenantModel


class BackupRecord(TenantModel):
    """
    Almacena copias de seguridad de la base de datos directamente en PostgreSQL.
    De este modo los backups son persistentes incluso en servidores cloud efímeros.
    Hereda de TenantModel para que cada agencia gestione sus propios respaldos.
    """

    TIPO_CHOICES = [
        ("manual", "Manual"),
        ("automatico", "Automático"),
    ]

    # Cuándo se creó el backup
    creado_en = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación",
    )

    # Quién lo creó (null = scheduler automático)
    creado_por = models.ForeignKey(
        "usuarios.Usuario",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="backups_creados",
        verbose_name="Creado por",
    )

    tipo = models.CharField(
        max_length=20,
        choices=TIPO_CHOICES,
        default="manual",
        verbose_name="Tipo de backup",
    )

    # Descripción/Notas opcionales
    descripcion = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Descripción",
    )

    # El contenido completo del backup (dumpdata JSON como texto)
    # TextField soporta contenido muy grande sin límite en PostgreSQL
    contenido_json = models.TextField(
        verbose_name="Contenido JSON del backup",
    )

    # Tamaño aproximado en bytes (calculado al guardar)
    tamanio_bytes = models.PositiveIntegerField(
        default=0,
        verbose_name="Tamaño (bytes)",
    )

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "Registro de Backup"
        verbose_name_plural = "Registros de Backup"

    def __str__(self):
        return f"Backup [{self.tipo}] - {self.creado_en.strftime('%Y-%m-%d %H:%M')} ({self.tamanio_bytes} bytes)"

    def save(self, *args, **kwargs):
        # Calcular tamaño automáticamente antes de guardar
        if self.contenido_json:
            self.tamanio_bytes = len(self.contenido_json.encode("utf-8"))
        super().save(*args, **kwargs)
