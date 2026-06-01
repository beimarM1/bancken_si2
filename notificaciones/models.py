from django.db import models
from django.conf import settings

class DispositivoUsuario(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delet
        
        
        
        
        e=models.CASCADE,
        related_name='dispositivos'
    )
    fcm_token = models.TextField(unique=True)
    plataforma = models.CharField(max_length=10, default='android')
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.usuario} - {self.fcm_token[:20]}..."