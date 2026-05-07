"""
Motor Actuarial y Sistema de Evaluación de Riesgo IA — CU10 + CU13
====================================================================
Módulo independiente que contiene:
  1. calcular_score_riesgo()  →  CU13: Score 0-100 + nivel de riesgo
  2. calcular_prima()         →  CU10: Prima actuarial ajustada

Diseñado para ser extensible a modelos ML en el futuro.
"""

from decimal import Decimal
from dateutil.relativedelta import relativedelta
from django.utils import timezone
from typing import Optional  # <-- IMPORTACIÓN AGREGADA AQUÍ

# ---------------------------------------------------------------------------
# TABLA DE PROFESIONES DE RIESGO
# ---------------------------------------------------------------------------
PROFESIONES_ALTO_RIESGO = {
    # riesgo muy alto (+40 pts)
    "MINERO": 40,
    "PILOTO": 38,
    "BOMBERO": 38,
    "POLICIA": 35,
    "MILITAR": 35,
    "BUZO": 38,
    "TRABAJADOR PETROLEO": 36,
    # riesgo moderado (+20 pts)
    "ELECTRICISTA": 20,
    "CONSTRUCCION": 22,
    "MOTOCICLISTA": 20,
    "CONDUCTOR": 18,
    "PESCADOR": 20,
    "GUARDIA SEGURIDAD": 18,
    # riesgo bajo (+5 pts)
    "VENDEDOR": 5,
    "COMERCIANTE": 5,
    "AGRICULTOR": 8,
}

# ---------------------------------------------------------------------------
# FACTORES DE FRECUENCIA DE PAGO (multiplicador sobre prima anual)
# ---------------------------------------------------------------------------
FACTOR_FRECUENCIA = {
    "ANUAL": Decimal("1.000"),  # Sin recargo
    "SEMESTRAL": Decimal("0.520"),  # 2 cuotas → prima * 0.52
    "TRIMESTRAL": Decimal("0.265"),  # 4 cuotas → prima * 0.265
    "MENSUAL": Decimal("0.090"),  # 12 cuotas → prima * 0.090 (recargo financiero)
}

# ---------------------------------------------------------------------------
# AJUSTE DE PRIMA SEGÚN NIVEL DE RIESGO
# ---------------------------------------------------------------------------
AJUSTE_PRIMA_POR_RIESGO = {
    "BAJO": Decimal("-0.05"),  # -5%  (prima reducida)
    "NORMAL": Decimal("0.00"),  # Sin ajuste
    "MODERADO": Decimal("0.15"),  # +15%
    "ALTO": Decimal("0.35"),  # +35%
    "RECHAZADO": Decimal("0.00"),  # No aplica (cotización no procede)
}


# ---------------------------------------------------------------------------
# CU13 — EVALUACIÓN DE RIESGO CON IA (Sistema de Scoring)
# ---------------------------------------------------------------------------


def _calcular_edad(fecha_nacimiento) -> int:
    """Calcula la edad exacta en años."""
    hoy = timezone.now().date()
    return relativedelta(hoy, fecha_nacimiento).years


def _score_por_edad(edad: int) -> tuple[int, str]:
    if edad <= 25:
        return 5, "Edad muy baja (≤25): riesgo mínimo"
    elif edad <= 35:
        return 10, "Edad baja (26-35): riesgo bajo"
    elif edad <= 45:
        return 20, "Edad media (36-45): riesgo moderado"
    elif edad <= 55:
        return 35, "Edad media-alta (46-55): riesgo elevado"
    elif edad <= 65:
        return 45, "Edad alta (56-65): riesgo alto"
    else:
        return 60, "Edad muy alta (>65): riesgo muy alto"


def _score_por_profesion(profesion: str) -> tuple[int, str]:
    if not profesion:
        return 0, "Profesión no especificada"
    prof_upper = profesion.upper().strip()
    for clave, puntos in PROFESIONES_ALTO_RIESGO.items():
        if clave in prof_upper:
            return puntos, f"Profesión de riesgo detectada: {profesion}"
    return 0, f"Profesión sin riesgo adicional: {profesion}"


"""
def _imc(peso_kg, altura_cm) -> float | None:
    ####Calcula el Índice de Masa Corporal.
    if not peso_kg or not altura_cm or float(altura_cm) == 0:
        return None
    return float(peso_kg) / ((float(altura_cm) / 100) ** 2)
"""


# <-- CORRECCIÓN AQUÍ: Optional[float] en lugar de float | None
def _imc(peso_kg, altura_cm) -> Optional[float]:
    """Calcula el Índice de Masa Corporal."""
    if not peso_kg or not altura_cm or float(altura_cm) == 0:
        return None
    return float(peso_kg) / ((float(altura_cm) / 100) ** 2)


"""
def _score_por_imc(imc: float | None) -> tuple[int, str]:
    if imc is None:
        return 0, "IMC no calculable (datos incompletos)"
    if imc < 18.5:
        return 10, f"Bajo peso (IMC={imc:.1f}): riesgo leve"
    elif imc < 25:
        return 0, f"Peso normal (IMC={imc:.1f})"
    elif imc < 30:
        return 10, f"Sobrepeso (IMC={imc:.1f}): riesgo leve"
    elif imc < 35:
        return 20, f"Obesidad grado I (IMC={imc:.1f}): riesgo moderado"
    else:
        return 35, f"Obesidad grado II+ (IMC={imc:.1f}): riesgo alto"
"""


# <-- CORRECCIÓN AQUÍ: Optional[float] en lugar de float | None
def _score_por_imc(imc: Optional[float]) -> tuple[int, str]:
    if imc is None:
        return 0, "IMC no calculable (datos incompletos)"
    if imc < 18.5:
        return 10, f"Bajo peso (IMC={imc:.1f}): riesgo leve"
    elif imc < 25:
        return 0, f"Peso normal (IMC={imc:.1f})"
    elif imc < 30:
        return 10, f"Sobrepeso (IMC={imc:.1f}): riesgo leve"
    elif imc < 35:
        return 20, f"Obesidad grado I (IMC={imc:.1f}): riesgo moderado"
    else:
        return 35, f"Obesidad grado II+ (IMC={imc:.1f}): riesgo alto"


def calcular_score_riesgo(usuario, cotizacion_data: dict) -> dict:
    """
    CU13 — Calcula el score de riesgo del cliente.

    Parámetros:
        usuario          → instancia del modelo Usuario
        cotizacion_data  → dict con los datos del formulario de cotización

    Retorna:
        {
          "score": int (0-100),
          "nivel": str,
          "detalle": dict (factores desglosados)
        }
    """
    score = 0
    detalle = {}

    # 1. EDAD (peso: 30%)
    if usuario.fecha_nacimiento:
        edad = _calcular_edad(usuario.fecha_nacimiento)
        pts, desc = _score_por_edad(edad)
        score += pts
        detalle["edad"] = {"puntos": pts, "descripcion": desc, "edad_calculada": edad}
    else:
        detalle["edad"] = {
            "puntos": 0,
            "descripcion": "Fecha de nacimiento no registrada",
        }

    # 2. TABAQUISMO (peso: 20%)
    es_fumador = usuario.es_fumador or cotizacion_data.get(
        "es_fumador_declarado", False
    )
    if es_fumador:
        score += 25
        detalle["tabaquismo"] = {
            "puntos": 25,
            "descripcion": "Fumador activo: riesgo significativo",
        }
    else:
        detalle["tabaquismo"] = {"puntos": 0, "descripcion": "No fumador"}

    # 3. PROFESIÓN (peso: 20%)
    pts_prof, desc_prof = _score_por_profesion(usuario.profesion_oficio or "")
    score += pts_prof
    detalle["profesion"] = {"puntos": pts_prof, "descripcion": desc_prof}

    # 4. IMC (peso: 15%)
    imc = _imc(
        cotizacion_data.get("peso_kg"),
        cotizacion_data.get("altura_cm"),
    )
    pts_imc, desc_imc = _score_por_imc(imc)
    score += pts_imc
    detalle["imc"] = {"puntos": pts_imc, "descripcion": desc_imc}

    # 5. ENFERMEDADES PREEXISTENTES (peso acumulado)
    enf_score = 0
    enfermedades = []
    if cotizacion_data.get("tiene_diabetes"):
        enf_score += 15
        enfermedades.append("Diabetes")
    if cotizacion_data.get("tiene_hipertension"):
        enf_score += 12
        enfermedades.append("Hipertensión")
    if cotizacion_data.get("tiene_enfermedad_cardiaca"):
        enf_score += 20
        enfermedades.append("Enfermedad cardíaca")
    if cotizacion_data.get("tiene_cancer_historial"):
        enf_score += 25
        enfermedades.append("Historial de cáncer")
    if cotizacion_data.get("tiene_enfermedad_respiratoria"):
        enf_score += 10
        enfermedades.append("Enfermedad respiratoria")
    if cotizacion_data.get("otras_enfermedades"):
        enf_score += 5
        enfermedades.append("Otras condiciones declaradas")
    score += enf_score
    detalle["enfermedades"] = {
        "puntos": enf_score,
        "descripcion": f"Enfermedades: {', '.join(enfermedades)}"
        if enfermedades
        else "Sin enfermedades declaradas",
    }

    # 6. HÁBITOS ADICIONALES
    hab_score = 0
    if cotizacion_data.get("consume_alcohol_frecuente"):
        hab_score += 10
    if cotizacion_data.get("practica_deportes_riesgo"):
        hab_score += 15
    score += hab_score
    detalle["habitos"] = {
        "puntos": hab_score,
        "descripcion": "Alcohol frecuente y/o deportes de riesgo",
    }

    # 7. CAPITAL SOLICITADO (a mayor capital, mayor riesgo de fraude/selección adversa)
    capital = float(cotizacion_data.get("capital_asegurado", 0))
    if capital >= 500_000:
        score += 10
        detalle["capital"] = {
            "puntos": 10,
            "descripcion": "Capital muy alto (≥$500k): revisión obligatoria",
        }
    elif capital >= 200_000:
        score += 5
        detalle["capital"] = {
            "puntos": 5,
            "descripcion": "Capital alto (≥$200k): evaluación reforzada",
        }
    else:
        detalle["capital"] = {
            "puntos": 0,
            "descripcion": "Capital dentro del rango estándar",
        }

    # Limitar score máximo a 100
    score = min(score, 100)

    # Determinar nivel de riesgo
    if score <= 25:
        nivel = "BAJO"
    elif score <= 45:
        nivel = "NORMAL"
    elif score <= 65:
        nivel = "MODERADO"
    elif score <= 80:
        nivel = "ALTO"
    else:
        nivel = "RECHAZADO"
    return {"score": score, "nivel": nivel, "detalle": detalle}


# ---------------------------------------------------------------------------
# CU10 — MOTOR ACTUARIAL (Cálculo de Prima)
# ---------------------------------------------------------------------------
def calcular_prima(
    plan,
    capital_asegurado,
    fecha_nacimiento,
    frecuencia_pago: str,
    nivel_riesgo: str,
    clausulas=None,
    recargo_medico_pct=Decimal("0"),
) -> dict:
    """
    CU10 + CU12 — Calcula la prima de un seguro de vida incluyendo ajuste médico.
    """
    capital = Decimal(str(capital_asegurado))
    tasa_base = Decimal(str(plan.tasa_base))

    # 1. Prima base anual (actuarial puro)
    prima_base = (capital / Decimal("1000")) * tasa_base

    # 2. Factor por edad
    factor_edad = Decimal("1.00")
    if fecha_nacimiento:
        edad = _calcular_edad(fecha_nacimiento)
        if edad < 30:
            factor_edad = Decimal("0.80")
        elif edad < 40:
            factor_edad = Decimal("1.00")
        elif edad < 50:
            factor_edad = Decimal("1.30")
        elif edad < 60:
            factor_edad = Decimal("1.65")
        else:
            factor_edad = Decimal("2.10")

    prima_base = prima_base * factor_edad

    detalle = {
        "capital_asegurado": float(capital),
        "tasa_base_plan": float(tasa_base),
        "factor_edad": float(factor_edad),
        "prima_base_sin_ajustes": float(prima_base),
    }

    # 3. Sobrecargo por cláusulas adicionales
    sobrecargo_total = Decimal("0")
    if clausulas:
        for clausula in clausulas:
            sobrecargo_total += Decimal(str(clausula.sobrecargo_porcentaje)) / Decimal(
                "100"
            )

    prima_con_clausulas = prima_base * (1 + sobrecargo_total)
    detalle["sobrecargo_clausulas_pct"] = float(sobrecargo_total * 100)

    # 4. Ajuste por nivel de riesgo IA (CU13)
    ajuste_riesgo = AJUSTE_PRIMA_POR_RIESGO.get(nivel_riesgo, Decimal("0.00"))
    prima_ajustada_ia = prima_con_clausulas * (1 + ajuste_riesgo)
    detalle["ajuste_riesgo_ia_pct"] = float(ajuste_riesgo * 100)

    # --- NUEVO: 4.5 Ajuste por Dictamen Médico (CU12) ---
    # Se aplica sobre la prima ya ajustada por la IA
    factor_medico = recargo_medico_pct / Decimal("100")
    prima_final_anual = prima_ajustada_ia * (1 + factor_medico)

    detalle["ajuste_medico_pct"] = float(recargo_medico_pct)
    detalle["prima_final_anual"] = float(prima_final_anual)

    # 5. Prima según frecuencia de pago
    # El factor de frecuencia se aplica sobre la prima anual FINAL (IA + Médico)
    factor_frec = FACTOR_FRECUENCIA.get(frecuencia_pago, Decimal("0.090"))
    prima_frecuencia = prima_final_anual * factor_frec

    detalle["factor_frecuencia"] = float(factor_frec)
    detalle["prima_por_frecuencia"] = float(prima_frecuencia)
    detalle["frecuencia_pago"] = frecuencia_pago

    return {
        "prima_base_anual": prima_base.quantize(Decimal("0.01")),
        "prima_ajustada_anual": prima_final_anual.quantize(
            Decimal("0.01")
        ),  # Ahora incluye el recargo médico
        "prima_por_frecuencia": prima_frecuencia.quantize(Decimal("0.01")),
        "factor_frecuencia_usado": frecuencia_pago,
        "detalle_calculo": detalle,
    }


# ---------------------------------------------------------------------------
# Recomendador Personalizado de Planes
# ---------------------------------------------------------------------------


def recomendar_planes(
    usuario, capital_objetivo, plazo_anios, frecuencia_pago, planes_disponibles
):
    """
    Sugiere los planes más adecuados ordenados por idoneidad.
    Criterios:
      - Capital dentro del rango del plan
      - Plazo dentro del rango del plan
      - Frecuencia de pago permitida
      - Mejor relación prima/capital para el perfil del usuario
    """
    sugerencias = []
    for plan in planes_disponibles:
        if not plan.estado:
            continue
        if not (
            plan.capital_minimo <= Decimal(str(capital_objetivo)) <= plan.capital_maximo
        ):
            continue
        if not (plan.plazo_minimo_anios <= plazo_anios <= plan.plazo_maximo_anios):
            continue
        if frecuencia_pago not in plan.get_frecuencias_list():
            continue
        sugerencias.append(plan)

    # Ordenar por tasa base (menor costo primero)
    return sorted(sugerencias, key=lambda p: p.tasa_base)
