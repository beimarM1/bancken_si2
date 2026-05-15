from django.apps import apps
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .services import (
    export_to_excel,
    generate_html_table,
    export_to_pdf,
    send_pdf_by_email,
    get_queryset_data_as_list,
)
from django.db import models

##import re
# Nota: google-genai se importa de forma lazy dentro del método para no romper el arranque
import json
from django.conf import settings
from tenants.mixins import TenantMixin  # Multi-Tenant SaaS



# Arquitectura Segura: Lista blanca de modelos permitidos "app_label.Modelo"
WHITELIST_MODELS = [
    "polizas_de_seguro.poliza",
    "cotizaciones.cotizacion",
    "ordenes_medicas.ordenmedica",
    "usuarios.usuario",
    "clientes.cliente",
    "planes_de_seguro.plandeseguro",
]


class ReporteMetadataView(TenantMixin, APIView):
    """
    GET /api/reportes/metadata/
    Devuelve un diccionario con los modelos permitidos y sus campos disponibles.
    Útil para construir selectores en el Frontend.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        self._get_tenant_or_403()
        metadata = {}
        for model_path in WHITELIST_MODELS:
            try:
                app_label, model_name = model_path.split(".")
                Model = apps.get_model(app_label, model_name)

                fields_info = []
                for field in Model._meta.get_fields():
                    if isinstance(field, (models.Field, models.ForeignKey)):
                        fields_info.append(
                            {
                                "name": field.name,
                                "label": getattr(
                                    field, "verbose_name", field.name
                                ).capitalize(),
                                "type": field.get_internal_type(),
                            }
                        )

                metadata[model_path] = {
                    "verbose_name": Model._meta.verbose_name.capitalize(),
                    "verbose_name_plural": Model._meta.verbose_name_plural.capitalize(),
                    "fields": fields_info,
                }
            except Exception:
                continue

        return Response(metadata, status=status.HTTP_200_OK)


class ReporteDinamicoView(TenantMixin, APIView):
    """
    GET /api/reportes/
    Parámetros:
    - modelo: app_label.modelo (Ej: usuarios.usuario)
    - export: json | excel | html | pdf | email (Default: json)
    ...
    """

    permission_classes = [IsAuthenticated]

    # 👇 ESTA LÍNEA (y todo lo de abajo) DEBE TENER SANGRÍA PARA ESTAR DENTRO DE LA CLASE
    def get(self, request):
        tenant = self._get_tenant_or_403()
        modelo_query = request.GET.get("modelo", "").lower()
        export_format = request.GET.get("export", "json").lower()
        email_to = request.GET.get("email_to")
        campos_raw = request.GET.get("campos")
        limit = request.GET.get("limit")

        # Procesar campos seleccionados
        fields = [c.strip() for c in campos_raw.split(",")] if campos_raw else None

        if not modelo_query:
            return Response(
                {"error": "Debe especificar el parámetro ?modelo=app.NombreModelo"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validación de Seguridad
        if modelo_query not in WHITELIST_MODELS:
            return Response(
                {"error": f"El modelo {modelo_query} no está permitido o no existe."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            app_label, model_name = modelo_query.split(".")
            Model = apps.get_model(app_label, model_name)
        except (ValueError, LookupError):
            return Response(
                {"error": "Formato inválido o modelo no encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Filtros Dinámicos Avanzados (CORREGIDO PARA BOOLEANOS)
        filtros = {}
        for key, value in request.GET.items():
            if key not in [
                "modelo",
                "export",
                "email_to",
                "campos",
                "limit",
                "ordering",
            ]:
                # --- NORMALIZACIÓN DE BOOLEANOS ---
                val_str = str(value).lower()
                if val_str in ["true", "1", "verdadero", "si"]:
                    valor_final = True
                elif val_str in ["false", "0", "falso", "no"]:
                    valor_final = False
                else:
                    valor_final = value
                # ----------------------------------

                if key.endswith("__in"):
                    if isinstance(valor_final, str):
                        filtros[key] = valor_final.split(",")
                    else:
                        filtros[key] = [valor_final]
                else:
                    filtros[key] = valor_final

        # Filtro explícito para Usuario (ya que no usa TenantManager)
        if model_name in ["usuario", "cliente", "agente"]:
            filtros["tenant"] = tenant

        try:
            queryset = Model.objects.filter(**filtros)

            # Soporte para ordenamiento
            ordering = request.GET.get("ordering")
            if ordering:
                queryset = queryset.order_by(*ordering.split(","))

            # Soporte para límite (Previsualización)
            if limit:
                queryset = queryset[: int(limit)]

        except Exception as e:
            return Response(
                {"error": f"Error al procesar la consulta: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Lógica Omnicanal
        if export_format == "json":
            data = get_queryset_data_as_list(queryset, fields)
            return Response(
                {"modelo": modelo_query, "total": queryset.count(), "data": data},
                status=status.HTTP_200_OK,
            )

        elif export_format == "excel":
            excel_buffer = export_to_excel(queryset, model_name, fields)
            response = HttpResponse(
                excel_buffer,
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            response["Content-Disposition"] = (
                f"attachment; filename=reporte_{model_name}.xlsx"
            )
            return response

        elif export_format == "html":
            html_content = generate_html_table(queryset, model_name, fields)
            return HttpResponse(html_content, content_type="text/html")

        elif export_format == "pdf":
            html_content = generate_html_table(queryset, model_name, fields)
            pdf_buffer = export_to_pdf(html_content)
            if not pdf_buffer:
                return Response(
                    {"error": "Error generando el PDF"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )
            response = HttpResponse(pdf_buffer, content_type="application/pdf")
            response["Content-Disposition"] = (
                f"attachment; filename=reporte_{model_name}.pdf"
            )
            return response

        elif export_format == "email":
            if not email_to:
                return Response(
                    {
                        "error": "Debe especificar el parámetro &email_to= para esta opción."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            html_content = generate_html_table(queryset, model_name, fields)
            pdf_buffer = export_to_pdf(html_content)
            if not pdf_buffer:
                return Response(
                    {"error": "Error generando el PDF"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            try:
                send_pdf_by_email(pdf_buffer, email_to, model_name)
                return Response(
                    {"mensaje": f"Reporte enviado exitosamente a {email_to}"},
                    status=status.HTTP_200_OK,
                )
            except Exception as e:
                return Response(
                    {"error": f"Error enviando correo: {str(e)}"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        return Response(
            {"error": "Formato no soportado."}, status=status.HTTP_400_BAD_REQUEST
        )


"""
class ReporteVoiceIntentView(APIView):
    
   ### POST /api/reportes/voice-intent/
    ####Body: {"text": "muéstrame las pólizas activas del cliente juan"}
    ###Devuelve la URL construida para el reporte.
    
    permission_classes = [IsAuthenticated]

    def post(self, request):
        text = request.data.get("text", "").lower()
        if not text:
            return Response(
                {"error": "No se proporcionó texto."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Diccionario básico de mapeo de intenciones
        # En el futuro esto puede llamar a un modelo de IA (OpenAI/Gemini)
        intent_map = {
            "póliza": "polizas_de_seguro.poliza",
            "cotización": "cotizaciones.cotizacion",
            "orden": "ordenes_medicas.ordenmedica",
            "usuario": "usuarios.usuario",
            "cliente": "clientes.cliente",
            "plan": "planes_de_seguro.plandeseguro",
        }

        # Detectar modelo
        modelo = None
        for key, val in intent_map.items():
            if key in text:
                modelo = val
                break

        if not modelo:
            return Response(
                {"error": "No se pudo identificar el modelo en el comando de voz."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Construcción básica de filtros
        params = [f"modelo={modelo}"]

        if "activa" in text or "activas" in text:
            params.append("estado=activa")
        if "pendiente" in text or "pendientes" in text:
            params.append("estado=pendiente")

        # Detección de cliente (keyword "cliente" seguida de nombre)
        match_cliente = re.search(r"cliente\\s+(\\w+)", text)
        if match_cliente:
            params.append(f"cliente__nombre__icontains={match_cliente.group(1)}")

        query_string = "&".join(params)
        generated_url = f"/api/reportes/?{query_string}"

        return Response(
            {"intent": text, "modelo_detectado": modelo, "url_generada": generated_url},
            status=status.HTTP_200_OK,
        )
"""


class ReporteVoiceIntentView(TenantMixin, APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        self._get_tenant_or_403()
        text = request.data.get("text", "")
        if not text:
            return Response(
                {"error": "No se proporcionó texto."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 1. Configuración del Cliente con el nuevo SDK
        try:
            from google import genai
        except ImportError:
            return Response(
                {"error": "El módulo google-generativeai no está instalado en el servidor."},
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )
        client = genai.Client(api_key=settings.GEMINI_API_KEY)

        # 2. System Prompt Refinado
        prompt_sistema = f"""
        Eres un experto en Django. Traduce lenguaje natural a parámetros de URL.
        Modelos permitidos: {WHITELIST_MODELS}
        
        Reglas:
        1. Identifica el modelo.
        2. Extrae filtros (usa __icontains para nombres, __gte/__lte para montos/fechas).
        3. Si mencionan "hoy", "ayer" o "mes actual", usa fechas reales (Hoy es {settings.TIME_ZONE} actual).
        4. Responde EXCLUSIVAMENTE con un JSON puro: 
           {{"modelo": "app.modelo", "filtros": {{"campo": "valor"}}}}
        """

        try:
            # 3. Llamada al modelo 2.5 Flash que confirmamos en tu lista
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"{prompt_sistema}\n\nComando: '{text}'",
            )

            # 4. Limpieza Robusta del JSON
            # El nuevo SDK a veces devuelve el texto con bloques ```json
            content = response.text
            if "```" in content:
                content = content.split("```json")[-1].split("```")[0].strip()

            result = json.loads(content)

            modelo_detectado = result.get("modelo")
            filtros = result.get("filtros", {})

            # Validar contra lista blanca
            if modelo_detectado not in WHITELIST_MODELS:
                return Response(
                    {"error": f"Modelo '{modelo_detectado}' no autorizado."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            # 5. Construcción de URL
            query_params = [f"modelo={modelo_detectado}"]
            for key, value in filtros.items():
                query_params.append(f"{key}={value}")

            generated_url = f"/api/reportes/?{'&'.join(query_params)}"

            return Response(
                {
                    "intent": text,
                    "modelo_detectado": modelo_detectado,
                    "url_generada": generated_url,
                    "debug_ia": result,
                },
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {"error": f"Error en el motor de IA: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
