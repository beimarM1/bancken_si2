from django.apps import apps
from django.http import HttpResponse, JsonResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .services import export_to_excel, generate_html_table, export_to_pdf, send_pdf_by_email, get_queryset_data_as_list

# Arquitectura Segura: Lista blanca de modelos permitidos "app_label.Modelo"
WHITELIST_MODELS = [
    "polizas_de_seguro.poliza",
    "cotizaciones.cotizacion",
    "ordenes_medicas.ordenmedica",
    "usuarios.usuario",
    "clientes.cliente", 
    "planes_de_seguro.plandeseguro",
]

from django.db import models

class ReporteMetadataView(APIView):
    """
    GET /api/reportes/metadata/
    Devuelve un diccionario con los modelos permitidos y sus campos disponibles.
    Útil para construir selectores en el Frontend.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        metadata = {}
        for model_path in WHITELIST_MODELS:
            try:
                app_label, model_name = model_path.split(".")
                Model = apps.get_model(app_label, model_name)
                
                fields_info = []
                for field in Model._meta.get_fields():
                    if isinstance(field, (models.Field, models.ForeignKey)):
                        fields_info.append({
                            "name": field.name,
                            "label": getattr(field, "verbose_name", field.name).capitalize(),
                            "type": field.get_internal_type()
                        })
                
                metadata[model_path] = {
                    "verbose_name": Model._meta.verbose_name.capitalize(),
                    "verbose_name_plural": Model._meta.verbose_name_plural.capitalize(),
                    "fields": fields_info
                }
            except Exception:
                continue
        
        return Response(metadata, status=status.HTTP_200_OK)

class ReporteDinamicoView(APIView):
    """
    GET /api/reportes/
    Parámetros:
    - modelo: app_label.modelo (Ej: usuarios.usuario)
    - export: json | excel | html | pdf | email (Default: json)
    - campos: lista separada por comas (Ej: id,nombre,cliente__nombre)
    - ordering: campo para ordenar (Ej: -fecha)
    - limit: número de registros (Ej: 5 para previsualización)
    - email_to: correo destino (requerido si export=email)
    - [filtros]: cualquier campo del modelo (Ej: estado=activo o monto__gte=100)
    """
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        modelo_query = request.GET.get("modelo", "").lower()
        export_format = request.GET.get("export", "json").lower()
        email_to = request.GET.get("email_to")
        campos_raw = request.GET.get("campos")
        limit = request.GET.get("limit")
        
        # Procesar campos seleccionados
        fields = [c.strip() for c in campos_raw.split(",")] if campos_raw else None

        if not modelo_query:
            return Response({"error": "Debe especificar el parámetro ?modelo=app.NombreModelo"}, status=status.HTTP_400_BAD_REQUEST)

        # Validación de Seguridad
        if modelo_query not in WHITELIST_MODELS:
            return Response({"error": f"El modelo {modelo_query} no está permitido o no existe."}, status=status.HTTP_403_FORBIDDEN)

        try:
            app_label, model_name = modelo_query.split(".")
            Model = apps.get_model(app_label, model_name)
        except (ValueError, LookupError):
            return Response({"error": "Formato inválido o modelo no encontrado."}, status=status.HTTP_404_NOT_FOUND)

        # Filtros Dinámicos Avanzados
        filtros = {}
        for key, value in request.GET.items():
            if key not in ["modelo", "export", "email_to", "campos", "limit", "ordering"]:
                if key.endswith("__in"):
                    filtros[key] = value.split(",")
                else:
                    filtros[key] = value

        try:
            queryset = Model.objects.filter(**filtros)
            
            # Soporte para ordenamiento
            ordering = request.GET.get("ordering")
            if ordering:
                queryset = queryset.order_by(*ordering.split(","))
            
            # Soporte para límite (Previsualización)
            if limit:
                queryset = queryset[:int(limit)]
                
        except Exception as e:
            return Response({"error": f"Error al procesar la consulta: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

        # Lógica Omnicanal
        if export_format == "json":
            data = get_queryset_data_as_list(queryset, fields)
            return Response({"modelo": modelo_query, "total": queryset.count(), "data": data}, status=status.HTTP_200_OK)

        elif export_format == "excel":
            excel_buffer = export_to_excel(queryset, model_name, fields)
            response = HttpResponse(excel_buffer, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = f'attachment; filename=reporte_{model_name}.xlsx'
            return response

        elif export_format == "html":
            html_content = generate_html_table(queryset, model_name, fields)
            return HttpResponse(html_content, content_type="text/html")

        elif export_format == "pdf":
            html_content = generate_html_table(queryset, model_name, fields)
            pdf_buffer = export_to_pdf(html_content)
            if not pdf_buffer:
                return Response({"error": "Error generando el PDF"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            response = HttpResponse(pdf_buffer, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename=reporte_{model_name}.pdf'
            return response

        elif export_format == "email":
            if not email_to:
                return Response({"error": "Debe especificar el parámetro &email_to= para esta opción."}, status=status.HTTP_400_BAD_REQUEST)
            
            html_content = generate_html_table(queryset, model_name, fields)
            pdf_buffer = export_to_pdf(html_content)
            if not pdf_buffer:
                return Response({"error": "Error generando el PDF"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            try:
                send_pdf_by_email(pdf_buffer, email_to, model_name)
                return Response({"mensaje": f"Reporte enviado exitosamente a {email_to}"}, status=status.HTTP_200_OK)
            except Exception as e:
                return Response({"error": f"Error enviando correo: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({"error": "Formato no soportado."}, status=status.HTTP_400_BAD_REQUEST)

import re

class ReporteVoiceIntentView(APIView):
    """
    POST /api/reportes/voice-intent/
    Body: {"text": "muéstrame las pólizas activas del cliente juan"}
    Devuelve la URL construida para el reporte.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        text = request.data.get("text", "").lower()
        if not text:
            return Response({"error": "No se proporcionó texto."}, status=status.HTTP_400_BAD_REQUEST)

        # Diccionario básico de mapeo de intenciones
        # En el futuro esto puede llamar a un modelo de IA (OpenAI/Gemini)
        intent_map = {
            "póliza": "polizas_de_seguro.poliza",
            "cotización": "cotizaciones.cotizacion",
            "orden": "ordenes_medicas.ordenmedica",
            "usuario": "usuarios.usuario",
            "cliente": "clientes.cliente",
            "plan": "planes_de_seguro.plandeseguro"
        }

        # Detectar modelo
        modelo = None
        for key, val in intent_map.items():
            if key in text:
                modelo = val
                break
        
        if not modelo:
            return Response({"error": "No se pudo identificar el modelo en el comando de voz."}, status=status.HTTP_404_NOT_FOUND)

        # Construcción básica de filtros
        params = [f"modelo={modelo}"]
        
        if "activa" in text or "activas" in text:
            params.append("estado=activa")
        if "pendiente" in text or "pendientes" in text:
            params.append("estado=pendiente")
            
        # Detección de cliente (keyword "cliente" seguida de nombre)
        match_cliente = re.search(r'cliente\s+(\w+)', text)
        if match_cliente:
            params.append(f"cliente__nombre__icontains={match_cliente.group(1)}")

        query_string = "&".join(params)
        generated_url = f"/api/reportes/?{query_string}"

        return Response({
            "intent": text,
            "modelo_detectado": modelo,
            "url_generada": generated_url
        }, status=status.HTTP_200_OK)
