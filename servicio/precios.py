"""Buscador de precios en vivo: Chilemat, Sodimac, Easy y Construmart.

- Una búsqueda solo ocurre cuando la persona pulsa Buscar (nunca en segundo plano).
- Cada tienda recibe solo el término del material, ya filtrado (sin datos personales).
- Los precios se muestran como "publicado en la tienda a las HH:MM": no son cotizaciones.
  La persona confirma formato, stock, sucursal y despacho antes de usarlos (decisión D-05).
- PRECIOS=simulado usa datos de ejemplo marcados como ficticios, para la demo y las pruebas.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import lru_cache
import json
import os
import re
import time
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from servicio.corpus import raiz
from servicio.seguridad import EntradaRechazada, es_inyeccion, normal, validar

TIENDAS = ("Chilemat", "Sodimac", "Easy", "Construmart")
HOSTS = {"www.chilemat.com", "www.sodimac.cl", "www.easy.cl", "www.construmart.cl"}
LIMITE_BYTES = 4_000_000
ESPERA = 8
POR_TIENDA = 6
VACIAS = {"de", "del", "para", "el", "la", "los", "las", "un", "una", "con", "y", "o", "en",
          "al", "tipo", "marca", "color", "precio", "comprar", "necesito", "quiero"}
EQUIVALENCIAS = {"fisura": "grieta", "grieta": "fisura", "latex": "pintura latex",
                 "ceramica": "ceramico", "ceramico": "ceramica", "masilla": "pasta muro"}
UNIDAD = re.compile(
    r"(?<![\dx/])(\d+(?:/\d+)?(?:[.,]\d+)?)\s*(kg|kilos?|kgs|gr|g|lts?|litros?|l|gl|gal(?:o|ó)n(?:es)?|ml|cc|m2|m²)\b",
    re.I)
A_BASE = {"kg": ("kg", 1), "kilo": ("kg", 1), "kilos": ("kg", 1), "kgs": ("kg", 1),
          "gr": ("kg", 0.001), "g": ("kg", 0.001), "l": ("litro", 1), "lt": ("litro", 1),
          "lts": ("litro", 1), "litro": ("litro", 1), "litros": ("litro", 1),
          "gl": ("litro", 3.785), "galon": ("litro", 3.785), "galones": ("litro", 3.785),
          "ml": ("litro", 0.001), "cc": ("litro", 0.001), "m2": ("m²", 1), "m²": ("m²", 1)}


class TiendaNoDisponible(RuntimeError):
    pass


def modo():
    return "simulado" if os.getenv("PRECIOS", "vivo").strip().lower() == "simulado" else "vivo"


# ---------------------------- términos de búsqueda ----------------------------

def limpiar(texto):
    """Término apto para una tienda: sin datos personales, sin tildes, sin relleno."""
    texto = validar(texto, maximo=70)
    if es_inyeccion(texto):
        raise EntradaRechazada("entrada_rechazada", "Escribe solo el nombre del material.")
    palabras = [p for p in re.findall(r"[a-z0-9]+", normal(texto)) if p not in VACIAS]
    if not any(p.isalpha() for p in palabras):
        raise ValueError("Escribe el nombre de un material.")
    return " ".join(palabras)


def variantes(termino):
    """Búsquedas de la más precisa a la más amplia: la frase, sin cifras, la equivalencia
    de la palabra principal y la palabra principal sola (máximo cuatro)."""
    palabras = termino.split()
    sin_cifras = [p for p in palabras if p.isalpha()]
    lista = [termino, " ".join(sin_cifras[:2]), EQUIVALENCIAS.get(raiz(sin_cifras[0]), ""),
             sin_cifras[0]]
    vistas = []
    for v in lista:
        if v and v not in vistas:
            vistas.append(v)
    return vistas[:4]


def coincidencia(termino, nombre):
    """Proporción de palabras del término que aparecen en el nombre del producto."""
    buscadas = {raiz(p) for p in termino.split() if p.isalpha()}
    presentes = {raiz(p) for p in re.findall(r"[a-z0-9]+", normal(nombre))}
    return len(buscadas & presentes) / len(buscadas) if buscadas else 0.0


def formato(nombre):
    """Contenido del envase leído del nombre: 'Saco 25 kg' -> (25.0, 'kg')."""
    m = UNIDAD.search(normal(nombre).replace("galón", "galon"))
    if not m:
        return None, None
    sigla = m.group(2).lower().replace("ó", "o")
    unidad, factor = A_BASE.get(sigla, (None, 1))
    # En pinturas «1g» o «1/4 g» es galón, no gramo: ningún tarro de pintura pesa 1 gramo.
    if sigla == "g" and re.search(r"pintur|latex|esmalte|oleo|barniz|sellador|anticorrosiv", normal(nombre)):
        unidad, factor = "litro", 3.785
    if not unidad:
        return None, None
    numero = m.group(1).replace(",", ".")
    if "/" in numero:
        arriba, abajo = numero.split("/")
        valor = float(arriba) / float(abajo) if float(abajo) else 0
    else:
        valor = float(numero)
    return (round(valor * factor, 3), unidad) if valor > 0 else (None, None)


# ---------------------------- red ----------------------------

class SoloTiendas(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, nuevo):
        if urlsplit(nuevo).netloc not in HOSTS or urlsplit(nuevo).scheme != "https":
            return None
        return super().redirect_request(req, fp, code, msg, headers, nuevo)


def obtener(url):
    """Descarga una página o JSON público de una tienda permitida."""
    partes = urlsplit(url)
    if partes.scheme != "https" or partes.netloc not in HOSTS:
        raise TiendaNoDisponible("dirección no permitida")
    pedido = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; FixMasterCotizador/1.0)",
                                   "Accept": "text/html,application/json"})
    try:
        with build_opener(SoloTiendas).open(pedido, timeout=ESPERA) as r:
            return r.read(LIMITE_BYTES).decode("utf-8", "replace")
    except OSError as error:
        raise TiendaNoDisponible(type(error).__name__) from None


# ---------------------------- lectores por tienda ----------------------------

def leer_chilemat(texto):
    filas = []
    for producto in json.loads(texto):
        enlace = producto.get("link", "")
        if urlsplit(enlace).netloc not in ("www.chilemat.com", "chilemat.com"):
            continue
        for item in producto.get("items", []):
            for vendedor in item.get("sellers", []):
                oferta = vendedor.get("commertialOffer") or {}
                precio, stock = oferta.get("Price"), oferta.get("AvailableQuantity")
                if isinstance(precio, (int, float)) and 0 < precio <= 1e8 and isinstance(stock, (int, float)) and stock > 0:
                    filas.append({"nombre": producto.get("productName", ""), "precio": round(precio),
                                  "enlace": enlace, "sku": str(item.get("itemId", ""))})
                    break
    return filas


def leer_sodimac(texto):
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', texto, re.S)
    if not m:
        return []
    filas = []

    def recorrer(nodo):
        if isinstance(nodo, dict):
            if "displayName" in nodo and isinstance(nodo.get("prices"), list):
                precios = [p.get("priceWithoutFormatting") for p in nodo["prices"]
                           if isinstance(p, dict) and isinstance(p.get("priceWithoutFormatting"), (int, float))]
                if precios and nodo.get("productId"):
                    filas.append({"nombre": nodo["displayName"], "precio": round(min(precios)),
                                  "enlace": f"https://www.sodimac.cl/sodimac-cl/product/{quote(str(nodo['productId']))}",
                                  "sku": str(nodo.get("skuId") or nodo["productId"])})
                return
            for valor in nodo.values():
                recorrer(valor)
        elif isinstance(nodo, list):
            for valor in nodo:
                recorrer(valor)

    recorrer(json.loads(m.group(1)))
    return filas


EASY = re.compile(r'"linkText":"([^"]{3,200})","productId":"(\d+)","sku":"(\d+)","productName":"([^"]{2,200})"')


def leer_easy(texto):
    filas = []
    for m in EASY.finditer(texto):
        ventana = texto[m.end(): m.end() + 4000]
        p = re.search(r'"prices":\{"currency":"CLP","normalPrice":(\d+),"offerPrice":(null|\d+)', ventana)
        if not p:
            continue
        precio = int(p.group(2)) if p.group(2) != "null" else int(p.group(1))
        nombre = json.loads(f'"{m.group(4)}"')
        filas.append({"nombre": nombre, "precio": precio,
                      "enlace": "https://www.easy.cl/" + m.group(1).lstrip("/"), "sku": m.group(3)})
    return filas


def busqueda_manual(tienda, termino):
    return {
        "Chilemat": "https://www.chilemat.com/" + quote(termino) + "?_q=" + quote(termino) + "&map=ft",
        "Sodimac": "https://www.sodimac.cl/sodimac-cl/search?Ntt=" + quote(termino),
        "Easy": "https://www.easy.cl/search/" + quote(termino),
        "Construmart": "https://www.construmart.cl/catalogsearch/result/?q=" + quote(termino),
    }[tienda]


FUENTES = {
    "Chilemat": (lambda t: "https://www.chilemat.com/api/catalog_system/pub/products/search/?ft="
                 + quote(t) + "&_from=0&_to=9", leer_chilemat),
    "Sodimac": (lambda t: "https://www.sodimac.cl/sodimac-cl/search?Ntt=" + quote(t), leer_sodimac),
    "Easy": (lambda t: "https://www.easy.cl/search/" + quote(t), leer_easy),
}


# ---------------------------- búsqueda ----------------------------

def ordenar(termino, filas):
    vistos, salida = set(), []
    for f in filas:
        clave = (f["sku"], f["nombre"])
        # Un nombre con marcas, caracteres de control o una orden escondida no se muestra.
        if clave in vistos or not f["nombre"] or re.search(r"[\x00-\x1f<>{}]", f["nombre"]) \
                or es_inyeccion(f["nombre"]) or not str(f.get("enlace", "")).startswith("https://"):
            continue
        vistos.add(clave)
        puntaje = coincidencia(termino, f["nombre"])
        if puntaje == 0:
            continue
        contenido, unidad = formato(f["nombre"])
        salida.append({**f, "nombre": f["nombre"][:150], "coincidencia": round(puntaje, 2),
                       "contenido": contenido, "unidad": unidad,
                       "por_unidad": round(f["precio"] / contenido) if contenido else None})
    salida.sort(key=lambda f: (-f["coincidencia"], f["precio"]))
    return salida[:POR_TIENDA]


def buscar_en(tienda, termino, ventana):
    """Resultado de una tienda: estado, productos y enlace a su búsqueda."""
    base = {"tienda": tienda, "enlace_busqueda": busqueda_manual(tienda, termino), "resultados": []}
    if tienda not in FUENTES:
        return {**base, "estado": "manual",
                "mensaje": "Abre su buscador, confirma el producto y registra el precio a mano."}
    url_de, leer = FUENTES[tienda]
    reunidos, intentos = [], 0
    try:
        for variante in variantes(termino):
            intentos += 1
            reunidos += leer(_descargar(url_de(variante), ventana))
            if len(ordenar(termino, reunidos)) >= 3 or intentos == 3:
                break
    except (TiendaNoDisponible, ValueError, KeyError, TypeError, AttributeError):
        if not reunidos:
            return {**base, "estado": "no_disponible",
                    "mensaje": "La tienda no respondió. Abre su buscador o vuelve a intentar."}
    resultados = ordenar(termino, reunidos)
    if not resultados:
        return {**base, "estado": "sin_resultados",
                "mensaje": "Sin coincidencias. Prueba con menos palabras o con otro nombre."}
    return {**base, "estado": "ok", "resultados": resultados, "mensaje": ""}


@lru_cache(maxsize=256)
def _descargar(url, ventana):
    return obtener(url)


def buscar(texto):
    """Busca un material en las cuatro tiendas a la vez."""
    termino = limpiar(texto)
    consultado = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if modo() == "simulado":
        return {"termino": termino, "modo": "simulado", "consultado": consultado,
                "tiendas": simulado(termino)}
    ventana = int(time.time() // 600)
    with ThreadPoolExecutor(max_workers=4) as grupo:
        tiendas = list(grupo.map(lambda t: buscar_en(t, termino, ventana), TIENDAS))
    return {"termino": termino, "modo": "vivo", "consultado": consultado, "tiendas": tiendas}


EJEMPLOS = [
    ("Chilemat", "Pintura látex blanco 1 galón (ejemplo ficticio)", 15990),
    ("Sodimac", "Pintura látex blanco 4 litros (ejemplo ficticio)", 19040),
    ("Easy", "Pintura látex blanco 10 litros (ejemplo ficticio)", 35700),
    ("Chilemat", "Cemento especial saco 25 kg (ejemplo ficticio)", 5950),
    ("Easy", "Cemento especial 25 kg (ejemplo ficticio)", 5690),
    ("Sodimac", "Pasta muro interior 5 kg (ejemplo ficticio)", 8990),
]


def simulado(termino):
    """Datos de ejemplo, siempre marcados como ficticios en el nombre."""
    salida = []
    for tienda in TIENDAS:
        filas = [{"nombre": n, "precio": p, "sku": f"EJ-{i}", "enlace": busqueda_manual(tienda, termino)}
                 for i, (t, n, p) in enumerate(EJEMPLOS) if t == tienda]
        resultados = ordenar(termino, filas)
        estado = "manual" if tienda == "Construmart" else ("ok" if resultados else "sin_resultados")
        salida.append({"tienda": tienda, "estado": estado, "resultados": resultados,
                       "enlace_busqueda": busqueda_manual(tienda, termino),
                       "mensaje": "Datos de ejemplo: no son precios reales."})
    return salida
