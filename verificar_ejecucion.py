"""Revisa los escenarios contra la composición en marcha (EJE-1 a EJE-5)."""
import re
import sys

from comprobaciones import RAIZ, filas_de_tabla, informar, leer
from ejecutar_escenarios import base_por_defecto, ejecutar
from ensayo_demo import pedir
from escenarios import ESCENARIOS


def eje1():
    requisitos = {f"RF-0{i}" for i in range(1, 8)}
    cubiertos = {c for e in ESCENARIOS for c in e["cubre"]}
    completos = all(e["pasos"] and all(len(p) == 5 and p[4] for p in e["pasos"]) for e in ESCENARIOS)
    faltan = sorted(requisitos - cubiertos)
    return len(ESCENARIOS) >= 5 and completos and not faltan, f"{len(ESCENARIOS)} escenarios" + (f"; sin escenario: {faltan}" if faltan else ", cubren RF-01 a RF-07")


def eje2():
    filas = filas_de_tabla(leer("docs/bitacora_ajustes.md"), lambda c: re.fullmatch(r"\d{4}-\d{2}-\d{2}", c))
    sin_archivo = [f[1] for f in filas if not all((RAIZ / a).exists() for a in re.findall(r"`([\w/.-]+)`", f[-1]))]
    return len(filas) >= 3 and not sin_archivo, f"{len(filas)} ajustes registrados"


def eje3(base):
    from urllib.parse import urlsplit
    partes = urlsplit(base)
    estado, _, segundos = pedir(partes.port, "GET", f"{partes.path}/salud")
    return estado == 200, f"/salud por la interfaz → {estado} en {segundos * 1000:.0f} ms"


def main():
    base = base_por_defecto()
    primera = ejecutar(base)
    segunda = ejecutar(base)
    pasan = sum(r["ok"] for r in primera)
    bitacora = re.search(r"Resultado vigente: (\d+) de (\d+) escenarios", leer("docs/bitacora_ajustes.md"))
    coherente = bool(bitacora) and (int(bitacora.group(1)), int(bitacora.group(2))) == (pasan, len(primera))
    repetible = [r["ok"] for r in primera] == [r["ok"] for r in segunda]
    fallas = [f"{r['id']}: {r['fallas'][0]}" for r in primera if not r["ok"]]
    return informar([
        ("EJE-1", "escenarios completos", *eje1()),
        ("EJE-2", "bitácora de ajustes", *eje2()),
        ("EJE-3", "la solución responde", *eje3(base)),
        ("EJE-4", "los escenarios se cumplen", pasan == len(primera), "; ".join(fallas) or f"{pasan} de {len(primera)} escenarios"),
        ("EJE-5", "repetible y coherente con la bitácora", repetible and coherente,
         "dos corridas iguales y la bitácora coincide" if repetible and coherente else "actualiza «Resultado vigente» en la bitácora"),
    ])


if __name__ == "__main__":
    sys.exit(main())
