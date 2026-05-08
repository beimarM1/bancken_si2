from django.test import TestCase
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from tenants.models import Tenant, Plan
from planes_de_seguro.models import PlanDeSeguro
from tipo_de_seguro.models import TipoSeguro

Usuario = get_user_model()

class TenantIsolationTest(TestCase):
    def setUp(self):
        # 1. Crear Tenant A (Agencia Norte)
        self.tenant_a = Tenant.objects.create(
            nombre="Agencia Norte", slug="norte", plan=Plan.PRO, suscripcion_activa=True
        )
        self.user_a = Usuario.objects.create_user(
            email="admin@norte.com", username="admin_norte", password="password123", tenant=self.tenant_a
        )

        # 2. Crear Tenant B (Agencia Sur)
        self.tenant_b = Tenant.objects.create(
            nombre="Agencia Sur", slug="sur", plan=Plan.BASICO, suscripcion_activa=True
        )
        self.user_b = Usuario.objects.create_user(
            email="admin@sur.com", username="admin_sur", password="password123", tenant=self.tenant_b
        )

        # 3. Crear datos base
        self.tipo_seguro = TipoSeguro.objects.create(nombre="Vida")

        # 4. Crear Plan de Seguro para Tenant A
        self.plan_norte = PlanDeSeguro.objects.create(
            tenant=self.tenant_a,
            nombre="Plan Vida Norte",
            tipo_seguro=self.tipo_seguro,
            descripcion="Exclusivo del Norte",
            tipo_plan="TEMPORAL",
            capital_minimo=10000,
            capital_maximo=100000,
            tasa_base=0.01
        )

        # 5. Crear Plan de Seguro para Tenant B
        self.plan_sur = PlanDeSeguro.objects.create(
            tenant=self.tenant_b,
            nombre="Plan Vida Sur",
            tipo_seguro=self.tipo_seguro,
            descripcion="Exclusivo del Sur",
            tipo_plan="TEMPORAL",
            capital_minimo=10000,
            capital_maximo=100000,
            tasa_base=0.01
        )

        self.client_a = APIClient()
        self.client_a.force_authenticate(user=self.user_a)

        self.client_b = APIClient()
        self.client_b.force_authenticate(user=self.user_b)

    def test_isolation_plan_norte_solo_visible_en_norte(self):
        """
        Verifica que el usuario de la Agencia Norte SOLO vea sus planes
        y NO los de la Agencia Sur.
        """
        # Hacemos la petición como si estuviéramos en el subdominio de Norte
        response = self.client_a.get('/api/planes/', HTTP_X_TENANT_SLUG='norte')
        self.assertEqual(response.status_code, 200)
        
        # DRF puede devolver paginado o no paginado. Extraemos la lista
        data_list = response.data.get('results', []) if isinstance(response.data, dict) else response.data
        nombres_planes = [plan['nombre'] for plan in data_list if 'nombre' in plan]
        self.assertIn("Plan Vida Norte", nombres_planes)
        self.assertNotIn("Plan Vida Sur", nombres_planes)

    def test_isolation_plan_sur_solo_visible_en_sur(self):
        """
        Verifica que el usuario de la Agencia Sur SOLO vea sus planes.
        """
        response = self.client_b.get('/api/planes/', HTTP_X_TENANT_SLUG='sur')
        self.assertEqual(response.status_code, 200)
        
        data_list = response.data.get('results', []) if isinstance(response.data, dict) else response.data
        nombres_planes = [plan['nombre'] for plan in data_list if 'nombre' in plan]
        self.assertIn("Plan Vida Sur", nombres_planes)
        self.assertNotIn("Plan Vida Norte", nombres_planes)

    def test_cross_tenant_access_denied(self):
        """
        Verifica que si un usuario del Tenant B intenta leer un recurso del Tenant A, falla.
        En DRF, un objeto que no está en el queryset devuelve 404 Not Found.
        """
        # El usuario de SUR intenta ver el detalle del plan de NORTE
        response = self.client_b.get(f'/api/planes/{self.plan_norte.id}/', HTTP_X_TENANT_SLUG='sur')
        
        # Como el TenantManager filtra la DB antes, el objeto simplemente "no existe" para este tenant
        self.assertEqual(response.status_code, 404)
