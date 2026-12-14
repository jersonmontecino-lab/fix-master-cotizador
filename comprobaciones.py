"""Formato común de los verificadores: una línea por regla y el recuento final."""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
DOCS = RAIZ / "docs"
os.environ.setdefault("PYTHONUTF8", "1")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def leer(ruta):
    archivo = RAIZ / ruta
    return archivo.read_text(encoding="utf-8") if archivo.exists() else ""


def informar(resultados, sufijo=""):
    """resultados: [(codigo, nombre, ok, detalle)]. Devuelve el código de salida."""
    cumplidas = 0
    for codigo, nombre, ok, detalle in resultados:
        cumplidas += bool(ok)
        print(f"{'PASA' if ok else 'FALLA'} {codigo} {nombre}" + (f": {detalle}" if detalle else ""))
    print(f"{cumplidas} de {len(resultados)} comprobaciones cumplidas{sufijo}")
    return 0 if cumplidas == len(resultados) else 1


def filas_de_tabla(texto, primera=None):
    """Filas de las tablas Markdown (sin encabezado ni separador) como listas de celdas."""
    filas = []
    for linea in texto.splitlines():
        if not linea.strip().startswith("|") or set(linea.replace("|", "").strip()) <= set("-: "):
            continue
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if primera is None or (celdas and primera(celdas[0])):
            filas.append(celdas)
    return filas
