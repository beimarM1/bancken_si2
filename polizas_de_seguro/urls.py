from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PolizaViewSet, BeneficiarioViewSet, TutorLegalViewSet, ExpedienteDocumentacionViewSet, RenovacionPolizaViewSet

router = DefaultRouter()
router.register(r'polizas', PolizaViewSet, basename='poliza')
router.register(r'beneficiarios', BeneficiarioViewSet, basename='beneficiario')
router.register(r'tutores', TutorLegalViewSet, basename='tutor')
router.register(r'expedientes', ExpedienteDocumentacionViewSet, basename='expediente')
router.register(r'renovaciones', RenovacionPolizaViewSet, basename='renovacion')

urlpatterns = [
    path('', include(router.urls)),
]