from django.contrib.auth.models import AbstractUser
from django.db import models

class Usuario(AbstractUser):
    email = models.EmailField("correo electrónico", unique=True, null=True, blank=True)

    # --- Datos de Identificación (CU29: OCR) ---
    TIPO_DOC_CHOICES = [
        ("CI", "Cédula de Identidad"),
        ("PAS", "Pasaporte"),
        ("CE", "Cédula de Extranjería"),
    ]
    GENERO_CHOICES = [
        ("M", "Masculino"),
        ("F", "Femenino"),
        ("O", "Otro"),
    ]

    tipo_documento = models.CharField(max_length=3, choices=TIPO_DOC_CHOICES, null=True, blank=True)
    ci = models.CharField("nro. documento", max_length=20, unique=True, null=True, blank=True)
    fecha_nacimiento = models.DateField("fecha de nacimiento", null=True, blank=True)
    genero = models.CharField(max_length=1, choices=GENERO_CHOICES, null=True, blank=True)
    telefono = models.CharField("teléfono", max_length=20, null=True, blank=True)
    direccion = models.TextField("dirección", null=True, blank=True)
    foto_perfil = models.ImageField(upload_to="perfiles/", null=True, blank=True)

    # --- Atributos para Agentes (Sincronizados con CU9) ---
    # Cambiamos 'codigo_agente' por 'codigo_licencia' para que coincida con tu serializador
    codigo_licencia = models.CharField(max_length=50, unique=True, null=True, blank=True)
    fecha_ingreso = models.DateField(null=True, blank=True)
    nivel = models.CharField(max_length=50, null=True, blank=True)
    comision_base_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    sucursal = models.CharField(max_length=100, null=True, blank=True)

    # --- Atributos de Riesgo para Clientes (CU26: IA) ---
    profesion_oficio = models.CharField(max_length=100, null=True, blank=True)
    es_fumador = models.BooleanField(default=False)
    ingresos_mensuales = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    # Configuración de Identidad
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    # --- Multi-Tenant SaaS ---
    # null=True: El superusuario global no pertenece a ningún tenant.
    # Los usuarios de agencias siempre tendrán tenant asignado al registrarse.
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="usuarios",
        verbose_name="Agencia"
    )

    def __str__(self):
        return f"{self.email if self.email else self.username}"