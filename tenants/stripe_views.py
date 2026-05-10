import stripe
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from .models import Tenant

# Usamos ÚNICAMENTE la Secret Key. Ya no necesitamos la Webhook Secret.
stripe.api_key = settings.STRIPE_SECRET_KEY

# Mapeo de planes a precios de Stripe (Esto normalmente va en BD o Variables de Entorno)
PLAN_PRICES = {
    "basico": "price_1TUozURwpyhYjFgr8StzYRw8",  # Reemplazar con ID real de Stripe
    "pro": "price_1TUp3yRwpyhYjFgrFAwi1KoY",  # Reemplazar con ID real de Stripe
    "premium": "price_1TUp4ORwpyhYjFgrmXhHJ9DY",  # Reemplazar con ID real de Stripe
}


class CreateCheckoutSessionView(APIView):
    """
    POST /api/tenants/crear-checkout-session/
    Genera un link de pago de Stripe para que la agencia pague su suscripción.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        tenant = getattr(request, "tenant", None)
        if not tenant:
            return Response(
                {"error": "No hay tenant asociado al request."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        plan = tenant.plan
        price_id = PLAN_PRICES.get(plan)

        if not price_id:
            return Response(
                {"error": "El plan actual no requiere pago o no existe en Stripe."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # URL del frontend (cambiar según el entorno)
        domain_url = "https://seguroia.netlify.app"  # Producción
        # domain_url = "http://localhost:3000"  # Desarrollo local

        try:
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[
                    {
                        "price": price_id,
                        "quantity": 1,
                    },
                ],
                mode="subscription",
                # Pasamos el {CHECKOUT_SESSION_ID} en la URL para que el frontend lo capture al volver
                success_url=domain_url
                + "/verificar-pago?session_id={CHECKOUT_SESSION_ID}",
                cancel_url=domain_url + "/planes-saas",
                client_reference_id=str(tenant.id),
                customer_email=request.user.email,
            )
            return Response({"checkout_url": checkout_session.url})
        except Exception as e:
            return Response(
                {"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class VerificarPagoView(APIView):
    """
    GET /api/tenants/verificar-pago/?session_id={id}
    El Frontend llama a esta vista cuando Stripe redirige al usuario de vuelta a la app.
    Verifica con Stripe si el pago fue exitoso y activa la suscripción.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        session_id = request.GET.get("session_id")
        tenant = getattr(request, "tenant", None)

        if not session_id or not tenant:
            return Response(
                {"error": "El parámetro session_id y el tenant son requeridos."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Preguntamos a Stripe el estado exacto de esta sesión usando nuestra Secret Key
            session = stripe.checkout.Session.retrieve(session_id)

            # Verificamos que el pago se haya completado
            if session.payment_status == "paid":
                # Seguridad extra: Verificamos que no nos estén inyectando una sesión de otra agencia
                if session.client_reference_id != str(tenant.id):
                    return Response(
                        {"error": "La sesión de pago no pertenece a esta agencia."},
                        status=status.HTTP_403_FORBIDDEN,
                    )

                # Si todo está bien, actualizamos la Base de Datos
                tenant.stripe_subscription_id = session.subscription
                tenant.stripe_customer_id = session.customer
                tenant.suscripcion_activa = True
                tenant.save()

                return Response(
                    {
                        "mensaje": "Pago verificado. Suscripción activada exitosamente.",
                        "suscripcion_activa": True,
                    },
                    status=status.HTTP_200_OK,
                )
            else:
                # Si el usuario volvió pero su tarjeta fue rechazada o canceló a medio camino
                return Response(
                    {
                        "error": "El pago no ha sido procesado o falló.",
                        "estado_pago": session.payment_status,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        except Exception as e:
            return Response(
                {"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )