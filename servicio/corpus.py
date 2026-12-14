"""Recuperación del manual de Fix Master.

El manual es corto (doce archivos ficticios), así que se recupera por términos:
cada archivo se divide en oraciones y se puntúa por las palabras de la pregunta,
sin tildes y con singular y plural equivalentes. La decisión D-03 explica por qué
no se usa una base vectorial.
"""
from functools import lru_cache
from pathlib import Path
import re

from servicio.seguridad import es_inyeccion, normal

CORPUS = Path(__file__).resolve().parent.parent / "corpus"
MAXIMO_FRAGMENTOS = 4

VACIAS = set(
    "a al algo ante como con cual cuales cuanto de del el en es esta este hay la las lo los "
    "me mi para por que se si sin son su sus un una uno unos y o debo debe hago hacer necesito "
    "quiero tengo puedo cuando donde antes despues tambien muy mas trabajo trabajos".split()
)
SINONIMOS = {
    "grieta": "fisura", "trizadura": "fisura", "pintar": "pintura", "pinto": "pintura",
    "muro": "muro", "pared": "muro", "humedad": "humedad", "salitre": "humedad",
    "vinilico": "vinilico", "vinil": "vinilico", "ducha": "ducha", "wc": "bano",
    "banio": "bano", "pago": "pago", "pagar": "pago", "paga": "pago", "pagan": "pago",
    "cobra": "tarifa", "cobro": "tarifa", "cobrar": "tarifa", "cobran": "tarifa", "cuota": "pago", "abono": "pago", "anticipo": "pago",
    "tarifa": "tarifa", "jornada": "tarifa", "maestro": "maestro", "rendimiento": "rendimiento",
    "litro": "litro", "litros": "litro", "galon": "litro",
    # «¿cuánto cobra un maestro por día?» debe encontrar «60000 pesos diarios por maestro».
    "diario": "dia", "diaria": "dia", "peso": "tarifa", "precio": "tarifa", "cuesta": "tarifa", "valor": "tarifa",
}


def raiz(palabra):
    """Reduce plurales simples: fisuras -> fisura, muros -> muro, paredes -> pared."""
    palabra = SINONIMOS.get(palabra, palabra)
    for fin in ("es", "s"):
        if len(palabra) > 4 and palabra.endswith(fin):
            corta = palabra[: -len(fin)]
            return SINONIMOS.get(corta, corta)
    return palabra


def terminos(texto):
    palabras = re.findall(r"[a-z0-9²]+", normal(texto))
    return {raiz(p) for p in palabras if p not in VACIAS and len(p) > 1}


@lru_cache(maxsize=1)
def documentos():
    """[(fuente, titulo, [oraciones])] de cada archivo del manual."""
    salida = []
    for archivo in sorted(CORPUS.glob("*.txt")):
        lineas = archivo.read_text(encoding="utf-8").strip().splitlines()
        titulo = lineas[0].removeprefix("Título:").strip()
        oraciones = [o.strip() for l in lineas[1:] for o in re.split(r"(?<=\.)\s+", l)
                     if o.strip() and not es_inyeccion(o)]  # una orden escondida no llega al modelo
        salida.append((archivo.name, titulo, oraciones))
    return tuple(salida)


def recuperar(pregunta, maximo=MAXIMO_FRAGMENTOS):
    """Los fragmentos más pertinentes: [{fuente, titulo, texto, puntaje}]."""
    buscados = terminos(pregunta)
    if not buscados:
        return []
    puntuados = []
    for fuente, titulo, oraciones in documentos():
        del_titulo = terminos(titulo)
        for orden, oracion in enumerate(oraciones):
            comunes = buscados & (terminos(oracion) | del_titulo)
            if comunes:
                puntaje = len(comunes) + 0.5 * len(buscados & del_titulo)
                puntuados.append((puntaje, -orden, fuente, titulo, oracion))
    puntuados.sort(reverse=True)
    if not puntuados or puntuados[0][0] < 1:
        return []
    mejor = puntuados[0][0]
    # La fuente que mejor responde va primero; otra entra solo si responde igual de bien.
    # Así una pregunta por piso no arrastra el rendimiento del pintor por la palabra «maestro».
    mejor_por_fuente = {}
    for puntaje, _, fuente, *_ in puntuados:
        mejor_por_fuente.setdefault(fuente, puntaje)
    fuentes = {f for f, p in mejor_por_fuente.items() if p >= mejor}
    elegidos, vistos = [], set()
    for puntaje, _, fuente, titulo, oracion in puntuados:
        if fuente not in fuentes or puntaje < max(1, mejor * 0.6) or oracion in vistos:
            continue
        vistos.add(oracion)
        elegidos.append({"fuente": fuente, "titulo": titulo, "texto": oracion, "puntaje": puntaje})
        if len(elegidos) == maximo:
            break
    return elegidos
