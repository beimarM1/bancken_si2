from django.db import models
from django.conf import settings # ¡Importante!

class RegistroBitacora(models.Model):
    ACCIONES = (
        ('LOGIN', 'Iniciar Sesión'),
        ('LOGOUT', 'C'
        '
        
        '
        ''
        'rrar Sesión'),
        ('CREAR', 'Crear Registro'),
        ('EDITAR', 'Editar Registro'),
        ('ELIMINAR', 'Eliminar Registro'),
    )

    # Así nos conectamos a la app de usuarios de forma limpia
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    # Multi-Tenant: Aísla los logs por agencia
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name="Agencia"
    )
    accion = models.CharField("Acción", max_length=20, choices=ACCIONES)
    modulo = models.CharField("Módulo", max_length=50) # Ej: "Clientes", "Usuarios", "Ventas"
    detalle = models.TextField("Detalle")
    fecha = models.DateTimeField(auto_now_add=True)
    ip = models.GenericIPAddressField("Dirección IP", null=True, blank=True)

    class Meta:
        ordering = ['-fecha']

    def __str__(self):
        return f"{self.fecha.strftime('%Y-%m-%d %H:%M')} | {self.accion} - {self.modulo}"