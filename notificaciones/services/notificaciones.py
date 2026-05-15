import firebase_admin
from firebase_admin import credentials, messaging
from django.conf import settings
from notificaciones.models import DispositivoUsuario

if not firebase_admin._apps:
    cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
    firebase_admin.initialize_app(cred)

def enviar_notificacion_a_usuario(usuario, titulo: str, cuerpo: str, datos: dict = None):
    tokens = list(
        DispositivoUsuario.objects.filter(usuario=usuario).values_list('fcm_token', flat=True)
    )
    if not tokens:
        return

    for token in tokens:
        mensaje = messaging.Message(
            notification=messaging.Notification(title=titulo, body=cuerpo),
            data=datos or {},
            token=token,
        )
        try:
            messaging.send(mensaje)
        except messaging.UnregisteredError:
            DispositivoUsuario.objects.filter(fcm_token=token).delete()