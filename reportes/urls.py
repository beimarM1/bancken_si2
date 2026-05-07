from django.urls import path
from .views import ReporteDinamicoView, ReporteMetadataView, ReporteVoiceIntentView

urlpatterns = [
    path('', ReporteDinamicoView.as_view(), name='reporte_dinamico'),
    path('metadata/', ReporteMetadataView.as_view(), name='reporte_metadata'),
    path('voice-intent/', ReporteVoiceIntentView.as_view(), name='reporte_voice_intent'),
]
