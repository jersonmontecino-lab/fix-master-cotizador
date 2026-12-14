"""Corre las pruebas y escribe docs/matriz_pruebas.md: cada prueba con el requerimiento que
cubre, lo que se espera y su resultado. Uso: python matriz_pruebas.py"""
import ast
import hashlib
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from comprobaciones import DOCS, RAIZ

DESTINO = DOCS / "matriz_pruebas.md"
REQUERIMIENTOS = {
    "test_seguridad": "RNF-02", "test_recuperar": "RF-01, CA-02, CA-03", "test_cadena": "RF-01, RF-02",
    "test_fundamentacion": "RF-01, CA-03", "test_respaldo": "RF-01", "test_modelo": "RF-01, RNF-03",
    "test_prompt": "RF-01, RF-02", "test_precios": "RF-03, RF-04", "test_logica": "RF-04, RF-05, CA-04",
    "test_pdf": "RF-06, CA-06", "test_api": "CA-01, RNF-03", "test_interfaz_servidor": "RF-07, RNF-04",
    "test_interfaz_flujo": "RF-07", "test_armado": "RF-08, RF-09, CA-07, CA-08", "test_ensayo_demo": "Gate 3", "test_guion": "Gate 3", "test_gate3": "Gate 3",
}
FUERA_DE_PYTEST = [
    ("CA-05, RNF-01", "`verificar_servicio.py`", "9 de 10 consultas responden en menos de 5 s"),
    ("RNF-02", "`verificar_mitigaciones.py`", "Ningún ataque del catálogo pasa sin una limitación declarada"),
    ("RNF-04", "`verificar_stack.py`", "Los dos servicios arrancan sanos y la interfaz llega a la API"),
    ("RNF-05", "`buscar_secretos.py`", "Ni el repositorio ni la imagen contienen credenciales"),
]


def descripciones():
    """Primera línea del docstring de cada prueba, por módulo y nombre."""
    salida = {}
    for archivo in (RAIZ / "tests").rglob("test_*.py"):
        for nodo in ast.parse(archivo.read_text(encoding="utf-8")).body:
            if isinstance(nodo, ast.FunctionDef) and nodo.name.startswith("test_") and ast.get_docstring(nodo):
                salida[(archivo.stem, nodo.name)] = ast.get_docstring(nodo).splitlines()[0].rstrip(".")
    return salida


DESCRIPCIONES = {}


def esperado(nombre, modulo=""):
    base, _, parametro = nombre.partition("[")
    if (modulo, base) in DESCRIPCIONES:
        return DESCRIPCIONES[(modulo, base)] + (f" ({parametro.rstrip(']')})" if parametro else "")
    texto = base.removeprefix("test_").replace("_", " ")
    texto = texto[0].upper() + texto[1:]
    return texto + (f" ({parametro.rstrip(']')})" if parametro else "")


def huella(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()[:12]


def correr():
    with tempfile.TemporaryDirectory() as carpeta:
        xml = Path(carpeta) / "resultado.xml"
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={xml}"],
                       cwd=RAIZ, capture_output=True, text=True, errors="replace", timeout=300)
        casos = ET.parse(xml).getroot().iter("testcase")
        filas = []
        for caso in casos:
            modulo = caso.get("classname", "").split(".")[-1]
            nombre = caso.get("name")
            if caso.find("failure") is not None or caso.find("error") is not None:
                resultado, clase = "FALLA", "defecto"
            elif caso.find("skipped") is not None:
                motivo = caso.find("skipped").get("message", "")
                resultado, clase = "OMITIDA", "entorno: " + (motivo.split(":")[-1].strip() or "sin motivo")
            else:
                resultado, clase = "PASA", ""
            filas.append((modulo, nombre, resultado, clase))
    return filas


def commit():
    r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, capture_output=True, text=True)
    return r.stdout.strip() or "sin commit"


def main():
    DESCRIPCIONES.update(descripciones())
    filas = correr()
    pasan = sum(r == "PASA" for _, _, r, _ in filas)
    ids = [f"{m}::{n}" for m, n, _, _ in filas]
    lineas = ["# Matriz de pruebas", "",
              "Generada por `python matriz_pruebas.py`. Cada prueba dice qué requerimiento de la "
              "[ficha](ficha_diseno_funcional.md) cubre y qué se espera.", "",
              f"- Fecha: {time.strftime('%Y-%m-%d %H:%M')}",
              f"- Commit: {commit()}",
              f"- Resultado: {pasan} de {len(filas)} pruebas pasan",
              f"- Huella de las pruebas: {huella(ids)}", "",
              "| ID | Requerimiento | Prueba | Esperado | Resultado | Clasificación |", "|---|---|---|---|---|---|"]
    for i, (modulo, nombre, resultado, clase) in enumerate(filas, 1):
        lineas.append(f"| PR-{i:03d} | {REQUERIMIENTOS.get(modulo, 'sin requerimiento')} | `{modulo}::{nombre}` "
                      f"| {esperado(nombre, modulo)} | {resultado} | {clase} |")
    lineas += ["", "## Comprobaciones fuera de pytest", "",
               "Estos requerimientos se comprueban con un verificador porque necesitan la composición, "
               "tiempos o un recorrido completo. Su resultado vigente está en [gate3.md](gate3.md).", "",
               "| Requerimiento | Verificador | Esperado |", "|---|---|---|"]
    lineas += [f"| {r} | {v} | {e} |" for r, v, e in FUERA_DE_PYTEST]
    DESTINO.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"Escribí docs/matriz_pruebas.md: {pasan} de {len(filas)} pruebas pasan")
    return 0 if pasan == len(filas) else 1


if __name__ == "__main__":
    sys.exit(main())
