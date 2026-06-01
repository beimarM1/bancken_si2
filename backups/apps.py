from django.apps import AppConfig


class BackupsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "backups"




    
    verbose_name = "Copias de Seguridad"

    def ready(self):
        """
        Este método se ejecuta cuando Django arranca.
        Aquí iniciamos el scheduler de backups automáticos.
        """
        # Evitamos que se ejecute dos veces en modo debug (Django hace doble carga)
        import os
        if os.environ.get("RUN_MAIN") != "true" and os.environ.get("DJANGO_SETTINGS_MODULE"):
            return  # En tests y recargas evitamos doble inicio

        try:
            from .scheduler import iniciar_scheduler
            iniciar_scheduler()
        except Exception as e:
            # No rompemos el arranque del servidor si falla el scheduler
            print(f"[Backups] Advertencia: No se pudo iniciar el scheduler: {e} - apps.py:29")
