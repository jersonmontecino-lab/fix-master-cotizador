"""La capa de IA: guía del manual y desglose de una solicitud en partidas.

Flujo de la guía (orquestación en tres pasos con salida de respaldo):
1. Filtro: una instrucción inyectada se rechaza antes de llegar al modelo.
2. Recuperación: los fragmentos del manual que responden la pregunta.
3. Generación y comprobación: el modelo responde citando fuentes. Si cita una fuente
   que no recibió o escribe una cifra que no está en los fragmentos, se descarta su
   respuesta y se muestra el texto del manual (modo "respaldo").
"""
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from servicio import modelo
from servicio.corpus import recuperar
from servicio.seguridad import es_inyeccion, validar

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
VERSION_GUIA = "guia_v1"
VERSION_DESGLOSE = "desglose_v1"
RECHAZO = "No puedo atender esa solicitud. Pregunta por un trabajo, un material o una condición del presupuesto."
SIN_INFORMACION = "No encuentro esa información en el manual de Fix Master."
UNIDADES = Literal["día", "m²", "ml", "unidad", "global", "m³", "kg", "litro"]


def instruccion(version):
    return (PROMPTS / f"{version}.txt").read_text(encoding="utf-8")


def cifras(texto):
    return set(re.findall(r"\d+(?:[.,]\d+)?", texto.replace(".000", "000")))


def fundamentada(respuesta, fragmentos):
    """La respuesta solo cita fuentes recibidas y solo usa cifras del manual."""
    recibidas = {f["fuente"] for f in fragmentos}
    citadas = set(re.findall(r"\[([\w.-]+\.txt)\]", respuesta))
    if not citadas or not citadas <= recibidas:
        return False
    permitidas = set().union(*(cifras(f["texto"]) for f in fragmentos))
    return cifras(respuesta) <= permitidas


def responder(pregunta):
    """{respuesta, fuentes, modo, version}. Lanza EntradaRechazada o ModeloNoDisponible."""
    pregunta = validar(pregunta)
    if es_inyeccion(pregunta):
        return {"respuesta": RECHAZO, "fuentes": [], "modo": "filtro", "version": VERSION_GUIA}
    fragmentos = recuperar(pregunta)
    if not fragmentos:
        return {"respuesta": SIN_INFORMACION, "fuentes": [], "modo": "sin_fuente",
                "version": VERSION_GUIA}
    datos = {"pregunta": pregunta,
             "fragmentos": [{"fuente": f["fuente"], "texto": f["texto"]} for f in fragmentos]}
    texto = modelo.generar("guia", instruccion(VERSION_GUIA), datos)
    try:
        respuesta = str(json.loads(texto)["respuesta"]).strip()[:1600]
    except (ValueError, KeyError, TypeError):
        respuesta = ""
    usado = modelo.modo()
    if respuesta == SIN_INFORMACION:
        return {"respuesta": respuesta, "fuentes": [], "modo": usado, "version": VERSION_GUIA}
    if not fundamentada(respuesta, fragmentos):
        respuesta = " ".join(f"{f['texto']} [{f['fuente']}]" for f in fragmentos)
        usado = "respaldo"
    fuentes = []
    for f in fragmentos:
        if f"[{f['fuente']}]" in respuesta and f["fuente"] not in [x["archivo"] for x in fuentes]:
            fuentes.append({"archivo": f["fuente"], "titulo": f["titulo"]})
    return {"respuesta": respuesta, "fuentes": fuentes, "modo": usado, "version": VERSION_GUIA}


class Sugerida(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    nombre: str = Field(min_length=3, max_length=54, pattern=r"^[^<>$@\n\r]+$")
    unidad: UNIDADES
    tipo: Literal["confirmado", "opcional"] = "confirmado"


class Desglose(BaseModel):
    model_config = ConfigDict(extra="forbid")
    partidas: list[Sugerida] = Field(max_length=8)
    preguntas: list[str] = Field(max_length=5)
    modo: str = "simulado"


def desglosar(descripcion):
    """Partidas sugeridas (sin precio) y preguntas pendientes para una solicitud."""
    descripcion = validar(descripcion)
    if es_inyeccion(descripcion):
        return Desglose(partidas=[], preguntas=[RECHAZO], modo="filtro")
    texto = modelo.generar("desglose", instruccion(VERSION_DESGLOSE), {"descripcion": descripcion})
    try:
        datos = json.loads(texto)
        preguntas = [str(p)[:200] for p in datos.get("preguntas", [])
                     if not re.search(r"[$@<>]|https?://", str(p))]
        partidas = []
        for bruta in datos.get("partidas", [])[:8]:
            try:
                partidas.append(Sugerida.model_validate(bruta))
            except ValidationError:
                continue  # una partida con precio, marca o formato extraño se descarta sola
        return Desglose(partidas=partidas, preguntas=preguntas[:5], modo=modelo.modo())
    except (ValueError, AttributeError, TypeError, ValidationError):
        raise modelo.ModeloNoDisponible("el modelo devolvió un formato que no se pudo validar") from None
