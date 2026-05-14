"""
Views del módulo Backup/Restore.

Todos los endpoints requieren IsAdminUser (solo superusuarios o staff).

Endpoints disponibles:
  POST /api/backups/crear/       → Genera y descarga un backup JSON de la BD
  POST /api/backups/media/       → Genera y descarga un ZIP de los archivos media
  POST /api/backups/restaurar/   → Sube un .json y restaura la BD (¡DESTRUCTIVO!)
  GET  /api/backups/listar/      → Lista backups automáticos guardados en la BD
  GET  /api/backups/<id>/descargar/ → Descarga un backup guardado en la BD
"""

import io
import json
import zipfile
import logging
from datetime import datetime

from django.core.management import call_command
from django.http import HttpResponse, JsonResponse
from django.conf import settings
from rest_framework import status
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BackupRecord

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# 1. CREAR BACKUP MANUAL (descarga directa como JSON)
# ─────────────────────────────────────────────────────────────────────────────
class CrearBackupView(APIView):
    """
    POST /api/backups/crear/
    Genera un dumpdata completo de la BD y lo devuelve como descarga JSON.
    También lo guarda en la tabla BackupRecord para historial.
    Solo accesible para administradores.
    """

    # Permitimos tanto a Staff (Global) como a AdminAgencia
    permission_classes = [IsAuthenticated]

    def check_permissions(self, request):
        super().check_permissions(request)
        is_admin_agencia = request.user.groups.filter(name='AdminAgencia').exists()
        if not request.user.is_staff and not is_admin_agencia:
            self.permission_denied(
                request, message="No tiene permisos para gestionar copias de seguridad."
            )


    def post(self, request):
        descripcion = request.data.get("descripcion", "Backup manual")

        from django.db import connection
        try:
            # Asegurar conexión fresca para evitar errores de cursor en dumpdata
            connection.close()
            
            buffer = io.StringIO()
            call_command(
                "dumpdata",
                exclude=[
                    "contenttypes",
                    "auth.permission",
                    "admin.logentry",
                    "sessions.session",
                    "backups.backuprecord",
                ],
                indent=2,
                stdout=buffer,
            )
            contenido = buffer.getvalue()

            # Guardar en la BD para historial
            registro = BackupRecord.objects.create(
                tenant=request.tenant,
                tipo="manual",
                descripcion=descripcion,
                contenido_json=contenido,
                creado_por=request.user,
            )

            logger.info(
                f"[Backup Manual] Admin '{request.user}' creó backup ID={registro.id}"
            )

            # Nombre del archivo con timestamp
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"backup_segurIA_{timestamp}.json"

            # Devolver como descarga
            response = HttpResponse(contenido, content_type="application/json")
            response["Content-Disposition"] = f'attachment; filename="{filename}"'
            response["X-Backup-ID"] = str(registro.id)
            response["X-Backup-Size"] = str(registro.tamanio_bytes)
            return response

        except Exception as e:
            logger.error(f"[Backup Manual] Error: {e}", exc_info=True)
            return Response(
                {"error": f"Error generando el backup: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ─────────────────────────────────────────────────────────────────────────────
# 2. BACKUP DE ARCHIVOS MEDIA (ZIP descargable)
# ─────────────────────────────────────────────────────────────────────────────
class BackupMediaView(APIView):
    """
    POST /api/backups/media/
    Comprime toda la carpeta /media/ en un ZIP y la envía como descarga.
    Solo accesible para administradores.

    NOTA: Útil para hacer backup de documentos subidos (exámenes médicos,
    firmas, etc.). En producción cloud, los media deberían estar en S3/Cloudinary,
    en ese caso este endpoint no es necesario.
    """

    permission_classes = [IsAuthenticated]

    def check_permissions(self, request):
        super().check_permissions(request)
        is_admin_agencia = request.user.groups.filter(name='AdminAgencia').exists()
        if not request.user.is_staff and not is_admin_agencia:
            self.permission_denied(
                request, message="No tiene permisos para gestionar copias de seguridad."
            )


    def post(self, request):
        import os

        media_root = settings.MEDIA_ROOT

        if not os.path.exists(media_root):
            return Response(
                {"mensaje": "No existe la carpeta media o está vacía."},
                status=status.HTTP_200_OK,
            )

        try:
            zip_buffer = io.BytesIO()
            archivos_incluidos = 0

            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for dirpath, dirnames, filenames in os.walk(media_root):
                    for filename in filenames:
                        filepath = os.path.join(dirpath, filename)
                        # Ruta relativa dentro del ZIP
                        arcname = os.path.relpath(filepath, media_root)
                        zf.write(filepath, arcname)
                        archivos_incluidos += 1

            zip_buffer.seek(0)

            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"backup_media_segurIA_{timestamp}.zip"

            logger.info(
                f"[Backup Media] Admin '{request.user}' descargó media "
                f"({archivos_incluidos} archivos)"
            )

            response = HttpResponse(zip_buffer.getvalue(), content_type="application/zip")
            response["Content-Disposition"] = f'attachment; filename="{filename}"'
            response["X-Files-Count"] = str(archivos_incluidos)
            return response

        except Exception as e:
            logger.error(f"[Backup Media] Error: {e}", exc_info=True)
            return Response(
                {"error": f"Error generando el backup de media: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ─────────────────────────────────────────────────────────────────────────────
# 3. RESTAURAR BACKUP (⚠️ OPERACIÓN DESTRUCTIVA)
# ─────────────────────────────────────────────────────────────────────────────
class RestaurarBackupView(APIView):
    """
    POST /api/backups/restaurar/
    Recibe un archivo .json (subido como multipart/form-data con clave 'archivo')
    o un ID de backup existente (clave 'backup_id') y restaura la BD.

    ⚠️ ADVERTENCIA: Esta operación sobreescribe los datos existentes.
    Solo accesible para administradores.
    """

    permission_classes = [IsAuthenticated]

    def check_permissions(self, request):
        super().check_permissions(request)
        is_admin_agencia = request.user.groups.filter(name='AdminAgencia').exists()
        if not request.user.is_staff and not is_admin_agencia:
            self.permission_denied(
                request, message="No tiene permisos para gestionar copias de seguridad."
            )


    def post(self, request):
        backup_id = request.data.get("backup_id")
        archivo = request.FILES.get("archivo")

        if not backup_id and not archivo:
            return Response(
                {
                    "error": "Debe proporcionar 'backup_id' (ID de un backup guardado) "
                             "o 'archivo' (archivo .json subido)."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # ── Obtener el contenido JSON ─────────────────────────────────
            if backup_id:
                # Restaurar desde un backup guardado en la BD
                try:
                    registro = BackupRecord.objects.get(id=backup_id)
                    contenido = registro.contenido_json
                    fuente = f"BD (ID={backup_id}, creado el {registro.creado_en})"
                except BackupRecord.DoesNotExist:
                    return Response(
                        {"error": f"No existe un backup con ID={backup_id}."},
                        status=status.HTTP_404_NOT_FOUND,
                    )
            else:
                # Restaurar desde archivo subido
                contenido = archivo.read().decode("utf-8")
                fuente = f"archivo subido '{archivo.name}'"

            # Validar que sea JSON válido antes de intentar la restauración
            try:
                json.loads(contenido)
            except json.JSONDecodeError as e:
                return Response(
                    {"error": f"El archivo no es un JSON válido: {str(e)}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # ── Ejecutar loaddata ─────────────────────────────────────────
            fixture_buffer = io.StringIO(contenido)
            # loaddata acepta un objeto tipo-archivo con el fixture
            call_command("loaddata", "--format=json", "-", stdin=fixture_buffer)

            logger.warning(
                f"[Restauración] Admin '{request.user}' restauró la BD desde {fuente}"
            )

            return Response(
                {
                    "mensaje": "✅ Restauración completada exitosamente.",
                    "fuente": fuente,
                    "restaurado_por": str(request.user),
                },
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            logger.error(f"[Restauración] Error: {e}", exc_info=True)
            return Response(
                {"error": f"Error durante la restauración: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ─────────────────────────────────────────────────────────────────────────────
# 4. LISTAR BACKUPS GUARDADOS EN LA BD
# ─────────────────────────────────────────────────────────────────────────────
class ListarBackupsView(APIView):
    """
    GET /api/backups/listar/
    Devuelve la lista de todos los backups guardados en PostgreSQL
    (manuales y automáticos), sin el contenido JSON (demasiado grande).
    Solo accesible para administradores.
    """

    permission_classes = [IsAuthenticated]

    def check_permissions(self, request):
        super().check_permissions(request)
        is_admin_agencia = request.user.groups.filter(name='AdminAgencia').exists()
        if not request.user.is_staff and not is_admin_agencia:
            self.permission_denied(
                request, message="No tiene permisos para gestionar copias de seguridad."
            )


    def get(self, request):
        try:
            backups = BackupRecord.objects.all().values(
                "id",
                "tipo",
                "descripcion",
                "creado_en",
                "tamanio_bytes",
                "creado_por__email",
            )

            data = []
            for b in backups:
                tamanio_raw = b["tamanio_bytes"] or 0
                data.append(
                    {
                        "id": b["id"],
                        "tipo": b["tipo"],
                        "descripcion": b["descripcion"],
                        "creado_en": b["creado_en"].strftime("%Y-%m-%d %H:%M:%S UTC")
                        if b["creado_en"]
                        else None,
                        "tamanio_kb": round(tamanio_raw / 1024, 2),
                        "creado_por": b["creado_por__email"] or "Sistema (automático)",
                        "url_descarga": f"/api/backups/{b['id']}/descargar/",
                    }
                )

            return Response(
                {
                    "total": len(data),
                    "backups": data,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            logger.error(f"[Backup Listar] Error: {e}", exc_info=True)
            return Response(
                {"error": f"Error listando backups: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ─────────────────────────────────────────────────────────────────────────────
# 5. DESCARGAR UN BACKUP ESPECÍFICO DESDE LA BD
# ─────────────────────────────────────────────────────────────────────────────
class DescargarBackupView(APIView):
    """
    GET /api/backups/<id>/descargar/
    Descarga el contenido JSON de un backup guardado en la BD.
    Solo accesible para administradores.
    """

    permission_classes = [IsAuthenticated]

    def check_permissions(self, request):
        super().check_permissions(request)
        is_admin_agencia = request.user.groups.filter(name='AdminAgencia').exists()
        if not request.user.is_staff and not is_admin_agencia:
            self.permission_denied(
                request, message="No tiene permisos para gestionar copias de seguridad."
            )


    def get(self, request, pk):
        try:
            registro = BackupRecord.objects.get(id=pk)
        except BackupRecord.DoesNotExist:
            return Response(
                {"error": f"No existe un backup con ID={pk}."},
                status=status.HTTP_404_NOT_FOUND,
            )

        timestamp = registro.creado_en.strftime("%Y%m%d_%H%M%S")
        filename = f"backup_{registro.tipo}_{timestamp}.json"

        logger.info(
            f"[Descarga Backup] Admin '{request.user}' descargó backup ID={pk}"
        )

        response = HttpResponse(
            registro.contenido_json, content_type="application/json"
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
