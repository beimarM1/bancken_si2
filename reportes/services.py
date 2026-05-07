import pandas as pd
from io import BytesIO
from django.template.loader import render_to_string
from django.core.mail import EmailMessage
from xhtml2pdf import pisa
from django.conf import settings

def get_queryset_data_as_list(queryset, fields=None):
    """
    Convierte el QuerySet a una lista de diccionarios con los campos seleccionados.
    Soporta relaciones cruzadas (ej: cliente__nombre).
    """
    if not queryset.exists():
        return []
        
    model = queryset.model
    
    # Si no se especifican campos, obtenemos los campos base del modelo (no relaciones ManyToMany)
    if not fields:
        fields = [f.name for f in model._meta.get_fields() if not f.is_relation or f.many_to_one]
    
    data = []
    for obj in queryset:
        row = {}
        for field_path in fields:
            # Soporte para campos relacionales (ej: cliente__nombre)
            parts = field_path.split("__")
            value = obj
            try:
                for part in parts:
                    if value is None:
                        break
                    
                    # Manejar si el valor es un objeto o un diccionario
                    if isinstance(value, dict):
                        value = value.get(part)
                    else:
                        # Intentar obtener el display value si es el último componente
                        if part == parts[-1]:
                            display_method = f"get_{part}_display"
                            if hasattr(value, display_method):
                                value = getattr(value, display_method)()
                            else:
                                value = getattr(value, part, None)
                        else:
                            value = getattr(value, part, None)
                
                row[field_path] = str(value) if value is not None else ""
            except Exception:
                row[field_path] = ""
                
        data.append(row)
    return data

def export_to_excel(queryset, model_name, fields=None):
    """
    Devuelve un objeto BytesIO con el Excel generado.
    """
    data = get_queryset_data_as_list(queryset, fields)
    df = pd.DataFrame(data)
    
    output = BytesIO()
    # Para usar openpyxl como motor (es necesario pip install openpyxl)
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name=model_name, index=False)
    
    output.seek(0)
    return output

import base64
import os
from django.utils import timezone

def generate_html_table(queryset, model_name, fields=None):
    """
    Genera un HTML profesional con el reporte usando plantillas de Django.
    """
    data = get_queryset_data_as_list(queryset, fields)
    
    if not data:
        return f"<h1>Reporte: {model_name}</h1><p>No hay datos disponibles para los filtros aplicados.</p>"
        
    headers = list(data[0].keys())
    
    # Intentar cargar el logo generado
    logo_base64 = ""
    logo_path = r'C:\Users\USUARIO\.gemini\antigravity\brain\c514d0bf-4169-47e6-a163-0278ca3629d8\seguria_logo_1778168946104.png'
    if os.path.exists(logo_path):
        with open(logo_path, "rb") as image_file:
            logo_base64 = base64.b64encode(image_file.read()).decode('utf-8')

    context = {
        "headers": headers,
        "data": data,
        "model_name_cap": model_name.replace("_", " ").capitalize(),
        "total": queryset.count(),
        "fecha_generacion": timezone.now().strftime("%d/%m/%Y %H:%M"),
        "logo_base64": logo_base64,
    }
    
    return render_to_string("reportes/reporte_dinamico.html", context)

def export_to_pdf(html_content):
    """
    Convierte un string HTML a PDF usando xhtml2pdf.
    """
    output = BytesIO()
    pisa_status = pisa.CreatePDF(BytesIO(html_content.encode('UTF-8')), dest=output, encoding='UTF-8')
    if pisa_status.err:
        return None
    output.seek(0)
    return output

def send_pdf_by_email(pdf_buffer, email_to, model_name):
    """
    Envía el PDF generado al correo proporcionado.
    """
    subject = f"Reporte del Sistema: {model_name.capitalize()}"
    body = "Adjunto encontrará el reporte dinámico solicitado desde la plataforma."
    
    email = EmailMessage(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [email_to],
    )
    email.attach(f"reporte_{model_name}.pdf", pdf_buffer.read(), 'application/pdf')
    email.send(fail_silently=False)
