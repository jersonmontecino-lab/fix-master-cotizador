"""Escribe docs/registro_ejecucion.md con la ejecución de los escenarios en la composición.

Uso (con la composición levantada): python registrar_ejecucion.py
Conserva las secciones escritas a mano (Observaciones y Respaldos) si el archivo ya existe.
"""
import re
import subprocess
import sys
import time

from comprobaciones import DOCS, RAIZ, leer
from ejecutar_escenarios import base_por_defecto, ejecutar

DESTINO = DOCS / "registro_ejecucion.md"
MANUALES = ["Observaciones", "Respaldos"]
PENDIENTE = "(Escribir a mano después de revisar la ejecución.)"


def commit_del_codigo():
    r = subprocess.run(["git", "log", "-1", "--format=%h", "--", ".", ":(exclude)docs"], cwd=RAIZ,
                       capture_output=True, text=True)
    return r.stdout.strip() or "sin commit"


def version(orden):
    r = subprocess.run(orden, capture_output=True, text=True, errors="replace")
    return r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else "no disponible"


def secciones_manuales():
    actual = leer("docs/registro_ejecucion.md")
    salida = {}
    for nombre in MANUALES:
        m = re.search(rf"^## {nombre}\n(.*?)(?=^## |\Z)", actual, re.S | re.M)
        salida[nombre] = m.group(1).strip() if m else PENDIENTE
    return salida


def main():
    resultados = ejecutar(base_por_defecto())
    pasan = sum(r["ok"] for r in resultados)
    manuales = secciones_manuales()
    lineas = ["# Registro de ejecución", "",
              "La parte de arriba la escribe `python registrar_ejecucion.py` con la composición levantada; "
              "las secciones Observaciones y Respaldos se escriben a mano y el script las conserva.", "",
              f"- Fecha: {time.strftime('%Y-%m-%d %H:%M')}",
              f"- Commit del código: {commit_del_codigo()}",
              f"- Docker: {version(['docker', 'version', '--format', '{{.Server.Version}}'])}",
              f"- Compose: {version(['docker', 'compose', 'version', '--short'])}",
              "- Modo: modelo simulado y tiendas simuladas, sin clave",
              f"- Resultado: {pasan} de {len(resultados)} escenarios pasan", "",
              "## Escenarios", "", "| ID | Escenario | Pasos | Resultado | Tiempo |", "|---|---|---|---|---|"]
    for r in resultados:
        lineas.append(f"| {r['id']} | {r['nombre']} | {r['pasos']} | {'PASA' if r['ok'] else 'FALLA'} | {r['ms']} ms |")
    for nombre in MANUALES:
        lineas += ["", f"## {nombre}", "", manuales[nombre]]
    DESTINO.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"Escribí docs/registro_ejecucion.md: {pasan} de {len(resultados)} escenarios pasan")
    return 0 if pasan == len(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
