import os
import sys
import django
from dotenv import load_dotenv

# 2. Importaciones con silenciador para Ruff
from django.conf import settings  # noqa: E402
from google import genai  # noqa: E402

# 1. Configuración de entorno para que reconozca tu proyecto
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
load_dotenv()





os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()


def listar_modelos():
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    print("\n Listando Modelos Disponibles \n - gemini.py:24")
    try:
        # En la nueva librería, iteramos directamente sobre el resultado de list()
        for model in client.models.list():
            # Imprimimos el nombre y el ID de forma segura
            # La mayoría de modelos actuales soportan generación de contenido
            print(f"ID: {model.name} - gemini.py:30")
            print(f"Nombre: {model.display_name} - gemini.py:31")
            print(f"Descripción: {model.description} - gemini.py:32")
            print("" * 30)

    except Exception as e:
        print(f"Error al consultar modelos: {e} - gemini.py:36")


if __name__ == "__main__":
    listar_modelos()  # <--- ¡Asegúrate de que esta línea esté aquí!
