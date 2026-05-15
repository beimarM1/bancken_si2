from django.urls import path
from .views import RegistrarDispositivoView

urlpatterns = [
    path('dispositivos/', RegistrarDispositivoView.as_view(), name='registrar-dispositivo'),
]