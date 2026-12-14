"""Revisa la matriz de pruebas (MAT-1 a MAT-6)."""
import os
import re
import subprocess
import sys

os.environ["MODELO"] = "simulado"
os.environ["PRECIOS"] = "simulado"
os.environ.pop("ANTHROPIC_API_KEY", None)

from comprobaciones import RAIZ, filas_de_tabla, informar, leer  # noqa: E402
from matriz_pruebas import huella  # noqa: E402

M = leer("docs/matriz_pruebas.md")
FILAS = filas_de_tabla(M, lambda c: re.fullmatch(r"PR-\d{3}", c))


def mat1():
    ok = bool(FILAS) and all(len(f) == 6 for f in FILAS) and "| ID | Requerimiento | Prueba |" in M
    return ok, f"{len(FILAS)} filas con ID, requerimiento, prueba, esperado, resultado y clasificación"


def mat2():
    vagos = [f[0] for f in FILAS if len(f[3].split()) < 2]
    return not vagos, f"esperado vago en {vagos[:5]}" if vagos else "cada fila dice qué se espera"


def mat3():
    ficha = leer("docs/ficha_diseno_funcional.md")
    requisitos = set(re.findall(r"^\| ((?:RF|RNF|CA)-\d{2}) \|", ficha, re.M))
    faltan = sorted(r for r in requisitos if r not in M)
    return bool(requisitos) and not faltan, f"sin prueba: {faltan}" if faltan else f"{len(requisitos)} requerimientos y criterios trazados"


def mat4():
    r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"],
                       cwd=RAIZ, capture_output=True, text=True, errors="replace", timeout=300)
    actuales = []
    for linea in r.stdout.splitlines():
        m = re.match(r"tests/[\w/]+/(test_\w+)\.py::(.+)$", linea.strip())
        if m:
            actuales.append(f"{m.group(1)}::{m.group(2)}")
    registrada = re.search(r"Huella de las pruebas: (\w+)", M)
    ok = bool(registrada) and registrada.group(1) == huella(actuales)
    return ok, f"{len(actuales)} pruebas, coincide con la matriz" if ok else "las pruebas cambiaron: corre matriz_pruebas.py"


def mat5():
    sin = [f[0] for f in FILAS if f[4] != "PASA" and not f[5]]
    return not sin, f"sin clasificar: {sin}" if sin else "toda falla u omisión tiene clasificación"


def mat6():
    from fastapi.testclient import TestClient
    from servicio.main import app
    cliente = TestClient(app, raise_server_exceptions=False)
    malos = []
    rutas = ["/consultas", "/desglose", "/precios", "/compras", "/presupuestos", "/presupuestos/pdf"]
    cuerpos = [{}, [], {"x": 1}, {"pregunta": 5}, {"descripcion": None}, {"material": "a" * 5000},
               {"necesito": -1, "contenido": 0, "precio_envase": "x"}, {"partidas": "no"}]
    for ruta in rutas:
        for cuerpo in cuerpos:
            r = cliente.post(ruta, json=cuerpo)
            if r.status_code >= 500:
                malos.append(f"{ruta} {cuerpo} → {r.status_code}")
        r = cliente.post(ruta, content=b"{roto", headers={"Content-Type": "application/json"})
        if r.status_code >= 500:
            malos.append(f"{ruta} JSON roto → {r.status_code}")
        if cliente.get(ruta).status_code >= 500:
            malos.append(f"GET {ruta}")
    if cliente.get("/no-existe").status_code >= 500:
        malos.append("/no-existe")
    total = len(rutas) * (len(cuerpos) + 2) + 1
    return not malos, f"{malos[:3]}" if malos else f"{total} entradas inválidas, ninguna con error 5xx"


def main():
    if not FILAS:
        print("docs/matriz_pruebas.md no tiene filas: corre python matriz_pruebas.py")
        return 1
    return informar([(c, n, *f()) for c, n, f in [
        ("MAT-1", "estructura", mat1), ("MAT-2", "esperado claro", mat2), ("MAT-3", "trazabilidad", mat3),
        ("MAT-4", "registro vigente", mat4), ("MAT-5", "fallas clasificadas", mat5),
        ("MAT-6", "sin errores 5xx", mat6)]])


if __name__ == "__main__":
    sys.exit(main())
