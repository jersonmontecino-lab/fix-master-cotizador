"""Armado del presupuesto y redacción de la propuesta.

armar(): de una descripción salen las partidas en orden de ejecución, cada una con sus
materiales (sin precio, con el término para buscarlo en tiendas), la mano de obra en días,
los extras de toda obra, las preguntas para la visita y los supuestos de cada cantidad.

redactar(): con las partidas que dejó el encargado se redacta la propuesta con la estructura
de las cotizaciones de Fix Master: informe técnico (si se pide), alcance por partida con sus
pasos, condiciones generales, plazo, garantía con sus exclusiones, ventajas y consideraciones
de cada sistema, modalidad de pago y vigencia. Lo que es política de la empresa (garantía,
pago, vigencia) lo pone el código; el modelo solo redacta el informe, los pasos y las
condiciones propias del trabajo.

En modo simulado responden las partidas tipo de servicio/recetas.py. En modo real responde
el modelo con el manual como contexto; su salida se valida y lo que no cumple se descarta.
Los precios nunca los escribe el modelo: los materiales quedan sin precio y la mano de obra
toma las tarifas de referencia del manual, que el encargado puede cambiar.
"""
import json
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from servicio import modelo, recetas, sistemas
from servicio.corpus import recuperar
from servicio.guia import RECHAZO, instruccion
from servicio.logica import UNIDADES
from servicio.seguridad import es_inyeccion, validar

VERSION_ARMADO = "armado_v2"
VERSION_REDACCION = "redaccion_v2"
TEXTO = r"^[^<>$@\n\r]+$"
PROHIBIDO = re.compile(r"\$|\bclp\b|https?://|@|\bsodimac\b|\beasy\b|\bchilemat\b|\bconstrumart\b", re.I)


class Modelo(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)


class Item(Modelo):
    tipo: Literal["material", "mano de obra"]
    nombre: str = Field(min_length=2, max_length=54, pattern=TEXTO)
    buscar: str | None = Field(default=None, max_length=40, pattern=TEXTO)
    cantidad: float | None = Field(default=None, gt=0, le=100000)
    unidad: UNIDADES
    nota: str = Field(default="", max_length=90, pattern=r"^[^<>$@\n\r]*$")
    rol: Literal["maestro", "ayudante"] | None = None
    precio: int | None = None


class Sugerida(Modelo):
    nombre: str = Field(min_length=3, max_length=54, pattern=TEXTO)
    tipo: Literal["confirmado", "opcional"] = "confirmado"
    trabajo: str = Field(default="", max_length=30)
    pasos: list[str] = Field(default_factory=list, max_length=10)
    items: list[Item] = Field(default_factory=list, max_length=12)


def _limpiar_items(brutos):
    items = []
    for bruto in brutos or []:
        try:
            item = Item.model_validate(bruto)
        except ValidationError:
            continue  # un ítem con precio, marca o formato extraño se descarta solo
        if item.tipo == "mano de obra":
            item.rol = item.rol or ("ayudante" if "ayud" in item.nombre.lower() else "maestro")
            item.nombre = "Maestro" if item.rol == "maestro" else "Ayudante"
            item.unidad = "día"
            item.cantidad = item.cantidad or 1
            item.precio = recetas.TARIFAS[item.rol]
            item.buscar = None
        else:
            item.precio = None  # el precio de un material sale de una tienda, nunca del modelo
            item.buscar = item.buscar or item.nombre.lower()
        if PROHIBIDO.search(" ".join([item.nombre, item.buscar or "", item.nota])):
            continue
        items.append(item.model_dump())
    return items


def _pasos(brutos, maximo=8):
    salida = []
    for paso in brutos or []:
        paso = _frase(paso, 220)
        if len(paso) >= 8:
            salida.append(paso if paso.endswith(".") else paso + ".")
    return salida[:maximo]


def armar(descripcion, superficie=None, elegidos=None):
    """{titulo, trabajos, partidas, extras, preguntas, supuestos, superficie, modo, version}.

    elegidos: {trabajo: sistema} cuando el encargado cambia el sistema constructivo.
    """
    descripcion = validar(descripcion)
    vacio = {"titulo": "", "trabajos": [], "partidas": [], "extras": [], "preguntas": [], "supuestos": [],
             "superficie": None}
    if es_inyeccion(descripcion):
        return {**vacio, "preguntas": [RECHAZO], "modo": "filtro", "version": VERSION_ARMADO}
    m2 = superficie or recetas.superficie(descripcion)
    t = recetas.normal(descripcion)
    elegidos = {k: v for k, v in (elegidos or {}).items() if k in sistemas.TRABAJOS}
    trabajos = [(c, sistemas.sistema(c, elegidos.get(c) or recetas.sistema_por_texto(c, t)))
                for c, _ in recetas.detectar(t)]
    fragmentos = recuperar(descripcion, maximo=8)
    datos = {"descripcion": descripcion, "superficie_m2": m2, "elegidos": dict(trabajos),
             "sistemas": {c: sistemas.datos(c, s)["nombre"] for c, s in trabajos},
             "fragmentos": [{"fuente": f["fuente"], "texto": f["texto"]} for f in fragmentos]}
    texto = modelo.generar("armado", instruccion(VERSION_ARMADO), datos, max_tokens=8000)
    try:
        bruto = json.loads(texto)
        partidas = []
        for p in bruto.get("partidas", [])[:12]:
            try:
                # Un nombre largo se recorta: perder la partida entera por eso dejaría la obra incompleta.
                nombre = " ".join(str(p.get("nombre", "")).split())[:54].rstrip()
                sugerida = Sugerida.model_validate({**p, "nombre": nombre, "items": [], "pasos": []})
            except (ValidationError, TypeError):
                continue
            trabajo = sugerida.trabajo if sugerida.trabajo in dict(trabajos) else (trabajos[0][0] if trabajos else "")
            pasos = _pasos(p.get("pasos"))
            partidas.append({"nombre": sugerida.nombre, "tipo": sugerida.tipo, "pasos": pasos,
                             "descripcion": " ".join(pasos[:3]), "trabajo": trabajo,
                             "sistema": dict(trabajos).get(trabajo, ""), "items": _limpiar_items(p.get("items"))})
        preguntas = [str(q)[:200] for q in bruto.get("preguntas", []) if not PROHIBIDO.search(str(q))][:6]
        supuestos = [str(q)[:200] for q in bruto.get("supuestos", []) if not PROHIBIDO.search(str(q))][:8]
    except (ValueError, AttributeError, TypeError):
        raise modelo.ModeloNoDisponible("el modelo devolvió un formato que no se pudo validar") from None
    extras = recetas.extras(t) if partidas else []
    return {"titulo": recetas.titulo_profesional(trabajos, t) if partidas else "",
            "trabajos": [{"trabajo": c, "nombre": sistemas.TRABAJOS[c]["nombre"], "sistema": s,
                          "opciones": sistemas.opciones(c)} for c, s in trabajos],
            "partidas": partidas, "extras": extras, "preguntas": preguntas, "supuestos": supuestos,
            "superficie": m2, "modo": modelo.modo(), "version": VERSION_ARMADO,
            "fuentes": sorted({f["fuente"] for f in fragmentos})}


def calcular_materiales(descripcion, superficie=None, elegidos=None):
    """Cuánto material pide una labor: la lista de compra del armado, sin precios.

    {titulo, trabajos, superficie, materiales:[{nombre, buscar, cantidad, unidad, nota, partida}],
     dias_maestro, supuestos, preguntas, modo, version}. Una cantidad null se mide en la visita.
    """
    r = armar(descripcion, superficie, elegidos)
    materiales, dias = [], 0
    for p in r["partidas"]:
        for i in p["items"]:
            if i["tipo"] == "material":
                materiales.append({"nombre": i["nombre"], "buscar": i["buscar"], "cantidad": i["cantidad"],
                                   "unidad": i["unidad"], "nota": i["nota"], "partida": p["nombre"]})
            elif i.get("rol") == "maestro":
                dias += i["cantidad"] or 0
    return {"titulo": r["titulo"], "trabajos": r["trabajos"], "superficie": r["superficie"],
            "materiales": materiales, "dias_maestro": dias, "supuestos": r["supuestos"],
            "preguntas": r["preguntas"], "modo": r["modo"], "version": r["version"]}


class AlcanceRedactado(Modelo):
    partida: str = Field(min_length=1, max_length=54)
    pasos: list[str] = Field(default_factory=list, max_length=10)


class Informe(Modelo):
    texto: list[str] = Field(default_factory=list, max_length=5)
    conclusion: str = Field(default="", max_length=900)


class Redaccion(Modelo):
    alcance: list[AlcanceRedactado] = Field(default_factory=list, max_length=12)
    informe: Informe | None = None
    condiciones: list[str] = Field(default_factory=list, max_length=6)


def _frase(texto, largo):
    texto = re.sub(r"[<>\x00-\x1f]", " ", str(texto)).strip()
    return "" if PROHIBIDO.search(texto) else " ".join(texto.split())[:largo]


def redactar(datos):
    """Propuesta con el formato de Fix Master. datos: ver main.Encargo."""
    nombres = [p["nombre"] for p in datos["partidas"]]
    texto = " ".join([datos["titulo"], datos.get("notas") or ""] + nombres
                     + [" ".join(p.get("pasos") or []) + " " + (p.get("descripcion") or "") for p in datos["partidas"]])
    base = recetas.redactar(datos)  # política de la empresa y textos tipo: siempre presentes
    if es_inyeccion(texto):
        return {**base, "informe": None, "alcance": [], "condiciones": [RECHAZO], "modo": "filtro",
                "version": VERSION_REDACCION}
    salida = modelo.generar("redaccion", instruccion(VERSION_REDACCION), datos, max_tokens=6000)
    try:
        r = Redaccion.model_validate(json.loads(salida))
    except (ValueError, ValidationError):
        raise modelo.ModeloNoDisponible("el modelo devolvió un formato que no se pudo validar") from None
    redactados = {a.partida: _pasos(a.pasos) for a in r.alcance if a.partida in nombres}
    alcance = []
    for a in base["alcance"]:  # una partida sin redactar queda con sus pasos: nunca se pierde
        pasos = redactados.get(a["partida"]) or a["pasos"]
        alcance.append({"partida": a["partida"], "pasos": pasos})
    informe = None
    if datos.get("informe"):
        propio = r.informe
        parrafos = [f for x in (propio.texto if propio else [])[:4] if (f := _frase(x, 900))]
        conclusion = _frase(propio.conclusion, 900) if propio else ""
        informe = {"texto": parrafos or base["informe"]["texto"],
                   "conclusion": conclusion or base["informe"]["conclusion"]}
    condiciones = list(base["condiciones"])
    for c in r.condiciones[:3]:
        if (f := _frase(c, 300)) and f not in condiciones:
            condiciones.insert(-2, f)
    return {**base, "alcance": alcance, "informe": informe, "condiciones": condiciones[:12],
            "modo": modelo.modo(), "version": VERSION_REDACCION}
