"""Acceso al modelo de lenguaje.

MODELO=simulado (por defecto): respuestas deterministas construidas con el manual.
Sirve para la demo, las pruebas y el contenedor sin clave.
MODELO=real: llama a la API de Anthropic con ANTHROPIC_API_KEY. Si falta la clave
o el proveedor no responde, se lanza ModeloNoDisponible y la API contesta 503:
nunca se cambia a otro modelo sin avisar (decisión D-02).
"""
import json
import logging
import os
import re
import time

from servicio.corpus import terminos

MODELO_POR_DEFECTO = "claude-opus-5-5"
REGISTRO = logging.getLogger("fixmaster.modelo")


class ModeloNoDisponible(RuntimeError):
    def __init__(self, motivo):
        super().__init__(motivo)
        self.motivo = motivo


def modo():
    return "real" if os.getenv("MODELO", "simulado").strip().lower() == "real" else "simulado"


def clave():
    valor = os.getenv("ANTHROPIC_API_KEY", "").strip()
    return "" if valor in ("", "tu_clave_aqui") else valor


def generar(tarea, sistema, datos, max_tokens=4000):
    """Devuelve el texto del modelo para una tarea ("guia" o "desglose")."""
    inicio = time.perf_counter()
    if modo() == "simulado":
        texto = SIMULADOS[tarea](datos)
        uso = {"entrada": 0, "salida": 0}
    else:
        texto, uso = _real(sistema, datos, max_tokens)
    REGISTRO.info(json.dumps({"evento": "modelo", "tarea": tarea, "modo": modo(),
                              "ms": round((time.perf_counter() - inicio) * 1000), **uso}))
    return texto


def _real(sistema, datos, max_tokens):
    if not clave():
        raise ModeloNoDisponible("falta ANTHROPIC_API_KEY")
    import anthropic

    try:
        with anthropic.Anthropic(api_key=clave(), timeout=45, max_retries=1) as cliente:
            r = cliente.messages.create(
                model=os.getenv("MODELO_CLAUDE") or MODELO_POR_DEFECTO,
                system=sistema,
                max_tokens=max_tokens,
                thinking={"type": "adaptive"},
                output_config={"effort": "low"},
                messages=[{"role": "user", "content": json.dumps(datos, ensure_ascii=False)}],
            )
    except anthropic.APIError as error:
        raise ModeloNoDisponible(f"el proveedor respondió {type(error).__name__}") from None
    # Sin respaldo automático a otro modelo (D-02): un rechazo o un corte se informa.
    if r.stop_reason == "refusal":
        raise ModeloNoDisponible("el proveedor rechazó la consulta")
    if r.stop_reason != "end_turn":
        raise ModeloNoDisponible("respuesta incompleta")
    texto = "".join(p.text for p in r.content if p.type == "text").strip()
    texto = texto.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return texto, {"entrada": r.usage.input_tokens, "salida": r.usage.output_tokens}


# ---------- Modelo simulado: determinista y fundamentado en lo que recibe ----------

def _guia_simulada(datos):
    """Ordena los fragmentos por fuente y cita cada una entre corchetes."""
    por_fuente = {}
    for f in datos["fragmentos"]:
        por_fuente.setdefault(f["fuente"], []).append(f["texto"])
    partes = [" ".join(textos) + f" [{fuente}]" for fuente, textos in por_fuente.items()]
    return json.dumps({"respuesta": "\n\n".join(partes)}, ensure_ascii=False)


PARTIDAS_SIMULADAS = [
    (("pint", "muro", "pared"), [("Preparación de muros", "m²"), ("Pintura de muros", "m²")]),
    (("fisura", "grieta", "trizadura"), [("Reparación de fisuras", "ml")]),
    (("piso", "proteg", "cubre"), [("Protección de piso y muebles", "global")]),
    (("vinil",), [("Instalación de piso vinílico", "m²"), ("Junquillo", "ml")]),
    (("bano", "ducha"), [("Visita técnica de baño", "unidad"), ("Adaptación de ducha", "global")]),
]
PREGUNTAS_SIMULADAS = {
    "pintura": ["¿En qué estado está el muro?", "¿Hay humedad o salitre?",
                "¿Qué terminación y cuántas manos?", "¿Cuál es el rendimiento del fabricante?",
                "¿Cómo es el acceso a la altura de trabajo?"],
    "fisura": ["¿Cuántos metros lineales de fisura hay?"],
    "vinilico": ["¿En qué estado está la base?", "¿Hay que retirar el piso anterior?"],
    "bano": ["¿Cuál es el ancho de acceso?", "¿En qué estado están los desagües?"],
}


def _desglose_simulado(datos):
    texto = re.sub(r"[^a-z ]", " ", " ".join(sorted(terminos(datos["descripcion"]))))
    partidas, vistos = [], set()
    for claves, opciones in PARTIDAS_SIMULADAS:
        if any(c in texto for c in claves):
            for nombre, unidad in opciones:
                if nombre not in vistos:
                    vistos.add(nombre)
                    partidas.append({"nombre": nombre, "unidad": unidad,
                                     "tipo": "opcional" if "Reparación" in nombre else "confirmado"})
    preguntas = []
    for tema, lista in PREGUNTAS_SIMULADAS.items():
        if tema in texto or (tema == "pintura" and "pint" in texto):
            preguntas += lista
    return json.dumps({"partidas": partidas[:8], "preguntas": preguntas[:5]}, ensure_ascii=False)


def _armado_simulado(datos):
    from servicio import recetas
    armado = recetas.armar(datos["descripcion"], datos.get("superficie_m2"), datos.get("elegidos"))
    return json.dumps(armado, ensure_ascii=False)


def _redaccion_simulada(datos):
    from servicio import recetas
    return json.dumps(recetas.redactar(datos), ensure_ascii=False)


SIMULADOS = {"guia": _guia_simulada, "desglose": _desglose_simulado,
             "armado": _armado_simulado, "redaccion": _redaccion_simulada}
