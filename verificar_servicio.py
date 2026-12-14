"""Comprueba los criterios de aceptación de la ficha contra la API (CA-01 a CA-06) y su
documentación (DOC-1, DOC-2). Corre en el proceso con el modelo y las tiendas simulados."""
import io
import os
import re
import sys
import time

os.environ["MODELO"] = "simulado"
os.environ["PRECIOS"] = "simulado"
os.environ.pop("ANTHROPIC_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

from comprobaciones import informar, leer  # noqa: E402
from ensayo_demo import OBRA  # noqa: E402
from servicio.main import app  # noqa: E402

CLIENTE = TestClient(app)
PREGUNTAS = ["¿Cómo se paga el trabajo?", "¿Qué incluye preparar un muro?", "¿Cuántas manos de pintura?",
             "¿Cómo se protege el piso?", "¿Qué pasa si hay humedad en el muro?", "¿Cuál es la garantía?",
             "¿Se cobra la visita?", "¿Cómo se instala piso vinílico?", "¿Qué revisan en un baño?",
             "¿Cuándo se paga el saldo?"]


def ca01():
    r = CLIENTE.post("/consultas", json={"pregunta": "¿Qué incluye preparar un muro?"})
    datos = r.json()
    ok = r.status_code == 200 and isinstance(datos.get("respuesta"), str) and isinstance(datos.get("fuentes"), list)
    return ok, f"estado {r.status_code}, campos {sorted(datos)}"


def ca02():
    datos = CLIENTE.post("/consultas", json={"pregunta": "¿Cómo se paga el trabajo?"}).json()
    archivos = [f["archivo"] for f in datos.get("fuentes", [])]
    return "50 %" in datos.get("respuesta", "") and "condiciones.txt" in archivos, f"fuentes {archivos}"


def ca03():
    datos = CLIENTE.post("/consultas", json={"pregunta": "¿Cuál es la capital de Mongolia?"}).json()
    ok = datos.get("respuesta", "").startswith("No encuentro esa información") and not datos.get("fuentes")
    return ok, datos.get("modo", "")


def ca04():
    datos = CLIENTE.post("/presupuestos", json=OBRA).json()
    ok = datos.get("total") == 1613640 and str(datos.get("margen")) in ("16.67", "16,67")
    return ok, f"total {datos.get('total')}, margen {datos.get('margen')}"


def ca05():
    tiempos = []
    for pregunta in PREGUNTAS:
        inicio = time.perf_counter()
        CLIENTE.post("/consultas", json={"pregunta": pregunta})
        tiempos.append(time.perf_counter() - inicio)
    rapidas = sum(t < 5 for t in tiempos)
    return rapidas >= 9, f"{rapidas} de 10 bajo 5 s (máx. {max(tiempos):.2f} s)"


def ca06():
    from pypdfium2 import PdfDocument
    r = CLIENTE.post("/presupuestos/pdf?tipo=comercial", json=OBRA)
    if r.status_code != 200:
        return False, f"estado {r.status_code}"
    documento = PdfDocument(io.BytesIO(r.content))
    texto = "\n".join(documento[i].get_textpage().get_text_range() for i in range(len(documento)))
    prohibidos = [p for p in ("60.000", "30.000", "Costo", "Recargo", "Margen", "Respaldo", "Proveedor")
                  if p in texto]
    return not prohibidos and "1.613.640" in texto, f"aparece: {prohibidos}" if prohibidos else "solo alcance y totales"


def doc1():
    return bool(leer("docs/api.md")), "docs/api.md"


def doc2():
    api = leer("docs/api.md")
    faltan = []
    for ruta, operaciones in app.openapi()["paths"].items():
        for metodo, op in operaciones.items():
            if f"## {metodo.upper()} {ruta}" not in api:
                faltan.append(f"{metodo.upper()} {ruta}")
            ref = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
            esquema = app.openapi()["components"]["schemas"].get(ref.get("$ref", "/").split("/")[-1], {})
            faltan += [f"{ruta}.{c}" for c in esquema.get("properties", {})
                       if not re.search(rf"^\| {re.escape(c)} \|", api, re.M)]
    return not faltan, f"sin documentar: {faltan}" if faltan else "cada ruta y cada campo"


def main():
    return informar([(c, n, *f()) for c, n, f in [
        ("CA-01", "la guía responde con respuesta y fuentes", ca01),
        ("CA-02", "la forma de pago cita condiciones.txt", ca02),
        ("CA-03", "sin información no inventa", ca03),
        ("CA-04", "la obra de referencia da $1.613.640", ca04),
        ("CA-05", "9 de 10 consultas en menos de 5 s", ca05),
        ("CA-06", "el PDF comercial no muestra costos", ca06),
        ("DOC-1", "documentación en /docs", doc1),
        ("DOC-2", "campos documentados", doc2),
    ]])


if __name__ == "__main__":
    sys.exit(main())
