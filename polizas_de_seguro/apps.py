from django.apps import AppConfig


class PolizasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "polizas_de_seguro"  # <-- Debe coincidir con el nombre de tu carpeta

    def ready(self):
        pass
