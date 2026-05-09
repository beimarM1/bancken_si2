"""
Scheduler de backups automáticos usando APScheduler.

El job se ejecuta cada noche a medianoche (configurable) y guarda
un dumpdata completo de la BD en la tabla BackupRecord de PostgreSQL.
Esto garantiza que los backups sean persistentes en producción cloud.
"""

import io
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)

# ─── Singleton del scheduler ────────────────────────────────────────────────
_scheduler = None


def realizar_backup_automatico():
    """
    Función que ejecuta el backup.
    1. Llama a Django's dumpdata para obtener todos los datos como JSON.
    2. Guarda el resultado en la tabla BackupRecord de PostgreSQL.
    """
    from django.core.management import call_command
    from .models import BackupRecord

    logger.info("[Backup Automático] Iniciando backup programado...")

    try:
        # Capturar la salida de dumpdata en memoria (no en disco)
        buffer = io.StringIO()
        call_command(
            "dumpdata",
            # Excluimos tablas de administración y sesiones (no son útiles en restore)
            exclude=[
                "contenttypes",
                "auth.permission",
                "admin.logentry",
                "sessions.session",
                # Excluimos los propios backups para evitar recursión infinita
                "backups.backuprecord",
            ],
            indent=2,
            stdout=buffer,
        )
        contenido = buffer.getvalue()

        # Guardar en la base de datos
        registro = BackupRecord.objects.create(
            tipo="automatico",
            descripcion="Backup automático programado (nightly)",
            contenido_json=contenido,
        )

        logger.info(
            f"[Backup Automático] ✅ Backup guardado: ID={registro.id}, "
            f"Tamaño={registro.tamanio_bytes} bytes"
        )

        # Política de retención: conservar solo los últimos 30 backups automáticos
        # para no llenar la BD con datos históricos infinitos
        backups_viejos = BackupRecord.objects.filter(
            tipo="automatico"
        ).order_by("-creado_en")[30:]

        ids_a_borrar = list(backups_viejos.values_list("id", flat=True))
        if ids_a_borrar:
            BackupRecord.objects.filter(id__in=ids_a_borrar).delete()
            logger.info(f"[Backup Automático] 🗑️ {len(ids_a_borrar)} backup(s) antiguo(s) eliminado(s)")

    except Exception as e:
        logger.error(f"[Backup Automático] ❌ Error durante el backup: {e}", exc_info=True)


def iniciar_scheduler():
    """
    Registra e inicia el BackgroundScheduler de APScheduler.
    Se llama una sola vez desde BackupsConfig.ready().
    """
    global _scheduler

    if _scheduler is not None and _scheduler.running:
        logger.info("[Backup Scheduler] Ya está corriendo, omitiendo re-inicio.")
        return

    _scheduler = BackgroundScheduler(timezone="UTC")

    # ── Backup automático: todos los días a medianoche UTC ──────────────────
    _scheduler.add_job(
        realizar_backup_automatico,
        trigger=CronTrigger(hour=0, minute=0),   # 00:00 UTC cada día
        id="backup_nightly",
        name="Backup Automático Nocturno",
        replace_existing=True,
    )

    _scheduler.start()
    logger.info("[Backup Scheduler] ✅ Scheduler iniciado. Próximo backup: medianoche UTC.")
