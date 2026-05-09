from django.urls import path
from .views import (
    CrearBackupView,
    BackupMediaView,
    RestaurarBackupView,
    ListarBackupsView,
    DescargarBackupView,
)

urlpatterns = [
    # POST → Genera y descarga un backup JSON de la BD (también lo guarda en BD)
    path("backups/crear/", CrearBackupView.as_view(), name="backup-crear"),

    # POST → Genera y descarga un ZIP con los archivos media
    path("backups/media/", BackupMediaView.as_view(), name="backup-media"),

    # POST → Restaura la BD desde un archivo subido o un ID de backup guardado
    path("backups/restaurar/", RestaurarBackupView.as_view(), name="backup-restaurar"),

    # GET → Lista todos los backups guardados en la BD
    path("backups/listar/", ListarBackupsView.as_view(), name="backup-listar"),

    # GET → Descarga el contenido JSON de un backup guardado en la BD
    path("backups/<int:pk>/descargar/", DescargarBackupView.as_view(), name="backup-descargar"),
]
