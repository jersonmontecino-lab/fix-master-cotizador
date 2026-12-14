"""Genera docs/api.md a partir del contrato de la API y de llamadas de ejemplo.

Uso:
    python generar_api_md.py              escribe docs/api.md
    python generar_api_md.py --comprobar  confirma que docs/api.md está al día
Los ejemplos corren en el proceso con el modelo y las tiendas simulados.
"""
import argparse
import json
import os
import re
import sys

os.environ["MODELO"] = "simulado"
os.environ["PRECIOS"] = "simulado"
os.environ.pop("ANTHROPIC_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

from comprobaciones import DOCS, informar  # noqa: E402
from servicio.main import app  # noqa: E402

DESTINO = DOCS / "api.md"
OBRA = {
    "cliente": {"nombre": "Cliente de ejemplo", "comuna": "Ñuñoa"},
    "titulo": "Pintura interior 90 m²",
    "partidas": [
        {"nombre": "Maestro pintor", "cantidad": "10", "unidad": "día", "precio": 60000, "tipo": "mano de obra"},
        {"nombre": "Ayudante", "cantidad": "10", "unidad": "día", "precio": 30000, "tipo": "mano de obra"},
        {"nombre": "Insumos", "cantidad": "1", "unidad": "global", "precio": 230000, "tipo": "material",
         "fuente": "Proveedor de ejemplo · ejemplo ficticio"},
    ],
    "recargo": "20", "iva": "19", "plazo": 5,
    "condiciones": "Pago propuesto: 50 % al inicio y 50 % al término.", "revisado": True,
}
EJEMPLOS = {
    ("get", "/salud"): [None],
    ("post", "/consultas"): [{"pregunta": "¿Cómo se paga el trabajo?"}, {"pregunta": ""}],
    ("post", "/desglose"): [{"descripcion": "Pintar living con fisuras"}],
    ("post", "/precios"): [{"material": "pintura latex blanco"}],
    ("post", "/compras"): [{"necesito": "26", "contenido": "3.785", "precio_envase": 5034, "despacho": 5000}],
    ("post", "/presupuestos"): [OBRA],
    ("post", "/presupuestos/pdf"): [{**OBRA, "revisado": False}],
}


def tipo_de(propiedad, esquema):
    if "$ref" in propiedad:
        return propiedad["$ref"].split("/")[-1]
    if "anyOf" in propiedad:
        return " o ".join(tipo_de(p, esquema) for p in propiedad["anyOf"])
    if propiedad.get("type") == "array":
        return "lista de " + tipo_de(propiedad.get("items", {}), esquema)
    if "enum" in propiedad:
        return " | ".join(map(str, propiedad["enum"]))
    return propiedad.get("type", "valor")


def limites(propiedad):
    partes = []
    for clave, texto in [("minLength", "mín. {} car."), ("maxLength", "máx. {} car."), ("minimum", "≥ {}"),
                         ("exclusiveMinimum", "> {}"), ("maximum", "≤ {}"), ("maxItems", "máx. {} elementos"),
                         ("pattern", "patrón `{}`"), ("default", "por defecto {}")]:
        if clave in propiedad:
            partes.append(texto.format(propiedad[clave]))
    return ", ".join(partes)


def campos(nombre, componentes, vistos):
    if nombre in vistos or nombre not in componentes:
        return []
    vistos.add(nombre)
    esquema = componentes[nombre]
    requeridos = set(esquema.get("required", []))
    lineas = [f"`{nombre}`:", "", "| Campo | Tipo | Obligatorio | Límites |", "|---|---|---|---|"]
    anidados = []
    for campo, prop in esquema.get("properties", {}).items():
        lineas.append(f"| {campo} | {tipo_de(prop, esquema)} | {'sí' if campo in requeridos else 'no'} "
                      f"| {limites(prop)} |")
        for ref in re.findall(r"#/components/schemas/(\w+)", json.dumps(prop)):
            anidados.append(ref)
    lineas.append("")
    for ref in anidados:
        lineas += campos(ref, componentes, vistos)
    return lineas


def normalizar(texto):
    texto = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[+-]\d{2}:\d{2}|Z)?", "AAAA-MM-DDThh:mm:ss",
                   texto)
    return re.sub(r"\b\d{2}-\d{2}-\d{4}\b", "DD-MM-AAAA", texto)


def ejemplo(cliente, metodo, ruta, cuerpo):
    r = cliente.get(ruta) if metodo == "get" else cliente.post(ruta, json=cuerpo)
    if r.headers.get("content-type", "").startswith("application/json"):
        datos = r.json()
        if ruta == "/precios":  # solo el primer resultado de dos tiendas, para que se lea
            datos["tiendas"] = datos["tiendas"][:2]
        salida = json.dumps(datos, ensure_ascii=False, indent=2)
    else:
        salida = f"(archivo {r.headers.get('content-type')}, {len(r.content)} bytes)"
    lineas = []
    if cuerpo is not None:
        lineas += ["Petición:", "", "```json", json.dumps(cuerpo, ensure_ascii=False, indent=2), "```", ""]
    lineas += [f"Respuesta {r.status_code}:", "", "```json", normalizar(salida), "```", ""]
    return lineas


def generar():
    contrato = app.openapi()
    componentes = contrato.get("components", {}).get("schemas", {})
    cliente = TestClient(app)
    lineas = ["# API de Fix Master Cotizador", "",
              "Documento generado por `python generar_api_md.py` a partir del contrato de la API. "
              "Los ejemplos usan el modelo y las tiendas simulados.", "",
              "Todas las respuestas llevan la cabecera `X-Consulta`. Todo error responde con la misma forma: "
              "`{\"codigo\": \"...\", \"mensaje\": \"...\"}`.", "",
              "| Código | Estado | Cuándo |", "|---|---|---|",
              "| entrada_invalida | 422 | Un campo falta, sobra, es inválido o el cuerpo no es JSON |",
              "| datos_personales | 422 | El texto trae correo, teléfono, RUT, dirección, enlace o clave |",
              "| entrada_rechazada | 422 | El término de búsqueda trae una orden |",
              "| falta_revision | 409 | Se pide un PDF sin marcar la revisión |",
              "| falta_cliente | 422 | Se pide el PDF comercial sin el nombre del cliente |",
              "| no_encontrado | 404 | La ruta no existe |",
              "| metodo_no_permitido | 405 | La ruta existe con otro método |",
              "| modelo_no_disponible | 503 | Modo real sin clave o el proveedor no respondió |", ""]
    for ruta, operaciones in contrato["paths"].items():
        for metodo, op in operaciones.items():
            lineas += [f"## {metodo.upper()} {ruta}", "", (op.get("description") or op.get("summary", "")).strip(), ""]
            for p in op.get("parameters", []):
                lineas.append(f"Parámetro `{p['name']}` ({p['in']}): {tipo_de(p.get('schema', {}), {})}.")
                lineas.append("")
            ref = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
            if "$ref" in ref:
                lineas += campos(ref["$ref"].split("/")[-1], componentes, set())
            for cuerpo in EJEMPLOS.get((metodo, ruta), []):
                lineas += ejemplo(cliente, metodo, ruta, cuerpo)
    return "\n".join(lineas).rstrip() + "\n"


def main(argumentos=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--comprobar", action="store_true")
    a = p.parse_args(argumentos)
    texto = generar()
    if not a.comprobar:
        DESTINO.write_text(texto, encoding="utf-8")
        print(f"Escribí docs/api.md ({texto.count(chr(10))} líneas)")
        return 0
    actual = DESTINO.read_text(encoding="utf-8") if DESTINO.exists() else ""
    rutas = re.findall(r"^## (GET|POST) (\S+)", texto, re.M)
    return informar([
        ("API-1", "docs/api.md existe", bool(actual), ""),
        ("API-2", "documenta cada ruta", all(f"## {m} {r}" in actual for m, r in rutas), f"{len(rutas)} rutas"),
        ("API-3", "está al día con el contrato y los ejemplos", actual == texto,
         "" if actual == texto else "regenera con python generar_api_md.py"),
    ])


if __name__ == "__main__":
    sys.exit(main())
