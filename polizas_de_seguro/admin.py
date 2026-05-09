from django.contrib import admin
from .models import Poliza, Beneficiario, TutorLegal, RenovacionPoliza

admin.site.register(Poliza)
admin.site.register(Beneficiario)
admin.site.register(TutorLegal)
admin.site.register(RenovacionPoliza)