from django.contrib import admin
from .models import Tenant


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = [
        'nombre', 'slug', 'plan', 'suscripcion_activa',
        'limite_usuarios', 'limite_clientes', 'activo', 'creado_en'
    ]
    list_filter = ['plan', 'suscripcion_activa', 'activo']
    search_fields = ['nombre', 'slug', 'dominio_personalizado']
    readonly_fields = ['id', 'creado_en', 'actualizado_en']
    fieldsets = (
        ('Identidad', {
            'fields': ('id', 'nombre', 'slug', 'dominio_personalizado', 'logo', 'activo')
        }),
        ('Suscripción', {
            'fields': (
                'plan', 'suscripcion_activa', 'suscripcion_vence',
                'stripe_customer_id', 'stripe_subscription_id'
            )
        }),
        ('Límites del Plan', {
            'fields': ('limite_usuarios', 'limite_clientes'),
        }),
        ('Auditoría', {
            'fields': ('creado_en', 'actualizado_en'),
            'classes': ('collapse',)
        }),
    )
