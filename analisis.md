# Análisis del Backend - SegurIA

## 📋 Descripción General
**SegurIA** es una plataforma inteligente de seguros de vida basada en **Django 4.2.29** con arquitectura **Multi-Tenant SaaS**. Diseñada para agencias corredoras de seguros con integración de IA (Gemini), procesamiento de pagos (Stripe) y auditoría completa.

---

## 🏗️ Arquitectura General

### Stack Tecnológico
- **Backend**: Django 4.2.29 + Django REST Framework
- **Base de Datos**: PostgreSQL
- **Autenticación**: JWT (djangorestframework_simplejwt)
- **API Documentation**: drf-spectacular (OpenAPI/Swagger)
- **Pagos**: Stripe Integration
- **IA**: Google Gemini API
- **Email**: Brevo (antiguo Sendinblue)
- **Programación**: APScheduler
- **Reporte de Documentos**: ReportLab, xhtml2pdf, PyPDF

### Patrón Multi-Tenant SaaS
```
Arquitectura:
┌─────────────────────────────────┐
│  Global Admin (Superuser)       │
├─────────────────────────────────┤
│   Tenant 1 (Agencia A)          │
│   ├─ Usuarios                   │
│   ├─ Clientes                   │
│   └─ Pólizas                    │
├─────────────────────────────────┤
│   Tenant 2 (Agencia B)          │
│   ├─ Usuarios                   │
│   ├─ Clientes                   │
│   └─ Pólizas                    │
└─────────────────────────────────┘
```

---

## 📁 Estructura de Aplicaciones Django

### 1. **Core (configuración central)**
- `settings.py` - Configuración del proyecto (DEBUG, INSTALLED_APPS, MIDDLEWARE, BASES DE DATOS)
- `urls.py` - Enrutamiento principal de la API
- `asgi.py` / `wsgi.py` - Puntos de entrada para aplicación web
- **Características**: CORS habilitado, JWT, WhiteNoise para archivos estáticos

### 2. **Usuarios (CU1-4: Autenticación y Roles)**
- **Modelo**: `Usuario` (extiende AbstractUser de Django)
- **Campos Principales**:
  - Autenticación: email, contraseña, token JWT
  - Identidad: CI, tipo documento, fecha nacimiento, género
  - Datos Contacto: teléfono, dirección, foto perfil
  - Atributos Agente: código licencia, fecha ingreso, nivel, comisión
  - Atributos Cliente: profesión, es_fumador, ingresos mensuales
- **Endpoints**: Login, Register, Token Refresh, Profile Update
- **Multi-Tenant**: Cada usuario pertenece a un tenant (null para superusuario global)

### 3. **Bitácoras (CU7: Auditoría y Trazabilidad)**
- **Modelo**: `RegistroBitacora`
- **Funcionalidad**: Registra TODAS las acciones del usuario (CREATE, READ, UPDATE, DELETE)
- **Middleware**: `BitacoraMiddleware` intercepta requests y registra acciones
- **Campos**: usuario, acción, tabla afectada, datos antes/después, IP, timestamp
- **Permiso Especial**: `PermisoBitacora` para control granular de auditoría

### 4. **Tipo de Seguro**
- **Modelo**: `TipoDeSeguro`
- **Datos**: Nombre, descripción, código SURA, requisitos médicos
- **Relaciones**: Base para planes de seguros y cotizaciones

### 5. **Clientes (CU5: Gestión de Clientes)**
- **Campos**: Datos personales, beneficiarios, dirección, ocupación
- **Características**: Vinculación a agents/agencias, historial de pólizas

### 6. **Agentes (CU9: Gestión de Agentes)**
- **Modelo**: Extiende Usuario (con especialización de agente)
- **Datos**: Código agente, nivel jerárquico, comisión
- **Nota**: Migración reciente (0001_initial, 0002_delete_agente indica reestructuración)

### 7. **Planes de Seguro (CU8: Planes y Cláusulas)**
- **Relación**: Muchos-a-Uno con `TipoDeSeguro`
- **Datos**: Cobertura, deducible, prima base, cláusulas adicionales
- **Campos Especiales**: `tenant` para multi-tenancy (migración 0002)

### 8. **Cotizaciones (CU10, CU13: Motor Actuarial + IA)**
- **Modelo**: `Cotizacion`
- **Motor**: `motor.py` - Lógica de cálculo de primas
- **IA**: Integración con Gemini para evaluación de riesgo
- **Campos**: Cliente, plan, edad, evaluación riesgo, prima calculada, recargo médico
- **Historial**: Versiones de cotización para auditoría
- **Multi-Tenant**: Migración 0004 agregó soporte de tenants

### 9. **Órdenes Médicas (CU11, CU12)**
- **Modelo**: `OrdenMedica`
- **Datos**: Exámenes requeridos, resultados, evaluación médica
- **Workflow**: Solicitud → Realización → Evaluación

### 10. **Pólizas de Seguro**
- **Modelo**: `PolizaDeSeguro`
- **Datos**: Número de póliza, vigencia, estado, cliente, plan
- **Documentación**: `ExpedienteDocumentacion` para acopio de documentos
- **Estados**: Activa, Cancelada, Renovada, etc.
- **Migración Reciente**: Cambios en estructura de documentación (v4-v5)

### 11. **Tenants (Multi-Tenant SaaS)**
- **Modelo**: `Tenant` - Representa una agencia/corredora
- **Campos**:
  - `id` (UUID)
  - `nombre` (nombre de agencia)
  - `slug` (identificador único para subdominio)
  - `dominio_personalizado` (opcional)
  - `plan` (BASICO, PRO, PREMIUM)
  - Suscripción Stripe, días prueba, estado activo
- **Middleware**: `TenantMiddleware` inyecta tenant en cada request
- **Helpers**: `get_current_tenant()`, `set_current_tenant()` para acceso global
- **Integración**: Stripe para gestión de suscripciones SaaS

### 12. **Reportes (Dinámicos y Omnicanal)**
- **Tipos**: Reporte dinámico, exportación Excel/PDF
- **Servicios**: `services.py` - Lógica de generación
- **Templates**: HTML para rendering
- **Exportación**: Usa ReportLab, xhtml2pdf, pypdf

### 13. **Backups (CU-Backup)**
- **Modelo**: `Backup`
- **Funcionalidad**: Copias de seguridad y restauración de datos
- **Scheduler**: APScheduler para backups automáticos

### 14. **Administrador**
- **Funciones**: Gestión global, reportes administrativos

---

## 🔌 Integraciones Externas

### 1. **Google Gemini API**
- **Uso**: Evaluación IA de riesgo (CU13)
- **Clave**: `GEMINI_API_KEY` en `.env`
- **Script**: `gemini.py` - Script de prueba para listar modelos disponibles
- **Implementación**: Probable uso en `cotizaciones/motor.py`

### 2. **Stripe**
- **Uso**: Gestión de suscripciones SaaS por tenant
- **Claves**: `STRIPE_PUBLIC_KEY`, `STRIPE_SECRET_KEY` en `.env`
- **Archivo**: `tenants/stripe_views.py` - Webhooks y gestión
- **Planes**: BASICO, PRO, PREMIUM

### 3. **Brevo (Email)**
- **Uso**: Envío de emails transaccionales
- **Clave**: `BREVO_API_KEY` en `.env`
- **Config**: Django-anymail integrado

---

## 🔐 Seguridad y Middlewares

### Middleware Stack (Order importante)
```python
1. SecurityMiddleware - Seguridad general
2. CorsMiddleware - CORS (permite localhost:5173, netlify)
3. WhiteNoiseMiddleware - Archivos estáticos
4. SessionMiddleware - Sesiones Django
5. CommonMiddleware - Middleware común
6. CsrfMiddleware - CSRF protection
7. AuthenticationMiddleware - Autenticación
8. MessageMiddleware - Mensajes
9. ClickjackingMiddleware - Clickjacking protection
10. TenantMiddleware ⭐ - Inyecta tenant activo (CRÍTICO)
11. BitacoraMiddleware ⭐ - Registra todas las acciones
```

### Autenticación
- **JWT**: Token-based, refresh tokens con blacklist
- **Permisos**: `permissions.py` en bitacoras para control granular

---

## 📊 Modelos de Datos Clave

### Relaciones Principales
```
Usuario (AbstractUser)
├── tenant (ForeignKey → Tenant) [null=True]
├── email (único)
└── Especialización: Agente, Cliente

Tenant (Agencia)
├── nombre, slug, dominio_personalizado
├── plan (BASICO/PRO/PREMIUM)
└── suscripción Stripe

Cotizacion
├── cliente (ForeignKey → Usuario/Cliente)
├── plan_seguro (ForeignKey → PlanDeSeguro)
├── edad_cliente
├── evaluacion_riesgo_ia
├── prima_calculada
├── recargo_medico_aplicado
└── tenant (ForeignKey → Tenant)

PolizaDeSeguro
├── numero_poliza (único)
├── cliente (ForeignKey)
├── plan_seguro (ForeignKey)
├── fecha_vigencia_inicio, fin
├── estado
└── ExpedienteDocumentacion

PlanDeSeguro
├── nombre
├── tipo_seguro (ForeignKey)
├── cobertura, deducible
├── prima_base
└── tenant (ForeignKey)
```

---

## 🚀 Endpoints Principales (por app)

### Usuarios `/api/`
- `POST /usuarios/login/` - Autenticación
- `POST /usuarios/register/` - Registro nuevo tenant
- `GET /usuarios/profile/` - Perfil del usuario
- `PUT /usuarios/profile/` - Actualizar perfil
- `POST /api/token/refresh/` - Refresh JWT

### Clientes `/api/`
- `GET /clientes/` - Listar clientes del tenant
- `POST /clientes/` - Crear cliente
- `PUT /clientes/{id}/` - Actualizar cliente

### Cotizaciones `/api/`
- `GET /cotizaciones/` - Historial cotizaciones
- `POST /cotizaciones/` - Crear cotización (con cálculo IA)
- `GET /cotizaciones/{id}/` - Detalle cotización

### Pólizas `/api/`
- `GET /polizas/` - Listar pólizas del tenant
- `POST /polizas/` - Crear póliza
- `GET /polizas/{id}/` - Detalle póliza
- `POST /polizas/{id}/renovar/` - Renovación

### Bitácoras `/api/`
- `GET /bitacoras/` - Auditoría de acciones (admin)
- Filtros: usuario, tabla, acción, rango fechas

### Reportes `/api/reportes/`
- `GET /reportes/dinámico/` - Reportes personalizados
- Exportación: Excel, PDF

### Tenants `/api/tenants/`
- `POST /tenants/register/` - Registro nueva agencia (SaaS)
- `GET /tenants/{slug}/` - Información agencia
- Stripe webhooks para suscripciones

---

## 🗄️ Base de Datos

### Configuración
```python
DATABASE: COPIA_SEGUROS (PostgreSQL)
HOST: localhost:5432
USER: postgres
CREDENCIALES: En .env
```

### Migraciones Aplicadas
- Cada app tiene carpeta `migrations/` con historiales
- Ejemplo `cotizaciones`: 5 migraciones (evolución schema)
- Patrón: `0001_initial.py` → `XXXX_descripcion.py`

---

## 🔧 Configuración Actual

### DEBUG y ALLOWED_HOSTS
```python
DEBUG = False (en .env)
ALLOWED_HOSTS = "*"
```

### CORS
```python
ALLOWED_ORIGINS = [
    "http://localhost:5173",       # Frontend local (Vite)
    "https://seguroia.netlify.app" # Frontend producción
]
```

### Installed Apps (16 total)
1. corsheaders
2. django.contrib (auth, admin, contenttypes, sessions, messages, staticfiles)
3. rest_framework + JWT + Spectacular
4. Negocio: usuarios, bitacoras, tipo_de_seguro, clientes, agentes, administrador, anymail, planes_de_seguro, cotizaciones, ordenes_medicas, polizas_de_seguro, reportes
5. SaaS: tenants
6. Infraestructura: backups

---

## 📦 Dependencias Críticas

| Paquete | Versión | Propósito |
|---------|---------|----------|
| Django | 4.2.29 | Framework web |
| djangorestframework | 3.16.1 | API REST |
| djangorestframework_simplejwt | 5.5.1 | Autenticación JWT |
| drf-spectacular | 0.29.0 | Documentación OpenAPI |
| google-genai | 2.0.1 | IA Gemini |
| stripe | latest | Pagos SaaS |
| psycopg2-binary | 2.9.11 | PostgreSQL driver |
| pandas | 2.3.3 | Análisis datos/reportes |
| openpyxl | 3.1.5 | Excel export |
| reportlab | 4.5.0 | PDF generation |
| pillow | 11.3.0 | Image processing |
| APScheduler | 3.10.0+ | Scheduled tasks |
| django-anymail | 14.0 | Email (Brevo) |

---

## 🎯 Casos de Uso Cubiertos

| CU | Descripción | Apps |
|----|-------------|------|
| CU1-4 | Autenticación, registro, gestión de usuarios | usuarios |
| CU5 | Gestión de clientes | clientes |
| CU7 | Bitácora de auditoría | bitacoras |
| CU8 | Planes de seguro y cláusulas | planes_de_seguro |
| CU9 | Gestión de agentes | agentes |
| CU10 | Cotizaciones | cotizaciones |
| CU11-12 | Órdenes médicas y resultados | ordenes_medicas |
| CU13 | Motor actuarial + IA de riesgo | cotizaciones, gemini.py |
| CU29 | OCR para documentación | (requiere integración) |
| SaaS | Multi-tenant, suscripciones Stripe | tenants |
| Backup | Copias y restauración | backups |
| Reportes | Dinámicos, omnicanal | reportes |

---

## ⚙️ Configuración `.env` Requerida

```env
# Django
DJANGO_SECRET_KEY=***
DEBUG=False

# Base de datos
DB_NAME=COPIA_SEGUROS
DB_USER=postgres
DB_PASSWORD=***
DB_HOST=localhost
DB_PORT=5432

# IA
GEMINI_API_KEY=***

# Pagos
STRIPE_PUBLIC_KEY=pk_test_***
STRIPE_SECRET_KEY=sk_test_***

# Email
BREVO_API_KEY=***
```

---

## 🚨 Problemas/Observaciones

1. **Migraciones Pendientes**: Revisar si todas las migraciones están aplicadas
2. **DEBUG en Producción**: Asegurar que DEBUG=False
3. **Secretos**: Las claves en `.env` deben estar seguras (nunca en Git)
4. **CORS**: Actualmente permite `*` - Considerar restringir en producción
5. **Stripe**: Necesita validación de webhooks
6. **Gemini IA**: Script `gemini.py` es solo de prueba; implementación real en motor.py
7. **APScheduler**: Requiere configuración de persistent store para producción

---

## 🔄 Flujo de Datos Ejemplo: Cotización

```
Cliente solicita cotización
↓
POST /api/cotizaciones/
↓
Crear Cotizacion (Django ORM)
↓
Motor.py: Calcular prima base
↓
Gemini API: Evaluar riesgo → recargo médico
↓
Prima Final = Base + Recargo
↓
Guardar en DB
↓
Registrar en Bitacora (middleware)
↓
Response: Cotizacion JSON
```

---

## 📚 Documentación API

**Swagger/OpenAPI disponible en:**
- `http://localhost:8000/api/schema/` - Schema OpenAPI
- `http://localhost:8000/api/docs/` - Swagger UI

**Generado automáticamente por drf-spectacular**

---

## 🏁 Resumen Técnico

| Aspecto | Detalle |
|--------|---------|
| **Tipo** | API REST Multi-Tenant SaaS |
| **Framework** | Django 4.2 |
| **BD** | PostgreSQL |
| **Auth** | JWT |
| **IA** | Gemini |
| **Pagos** | Stripe |
| **Auditoría** | Middleware de bitácora completa |
| **Escalabilidad** | Multi-tenant con isolation por slug/ID |
| **Documentación** | OpenAPI (Swagger) automática |
| **Ambiente** | Variables de entorno (.env) |

---

**Última actualización**: 10 de mayo de 2026  
**Analista**: GitHub Copilot  
**Versión Backend**: Django 4.2.29
