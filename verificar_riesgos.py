"""Revisa la matriz de riesgos (RIE-1 a RIE-6)."""
import re
import sys

from comprobaciones import RAIZ, filas_de_tabla, informar, leer
from matriz_riesgos import RIESGOS, UMBRAL_LIMITACION, generar

M = leer("docs/matriz_riesgos.md")
FILAS = filas_de_tabla(M, lambda c: re.fullmatch(r"R-\d{2}", c))


def rie1():
    ok = len(FILAS) >= 5 and all(len(f) == 12 for f in FILAS)
    return ok, f"{len(FILAS)} riesgos con probabilidad, impacto, mitigación, evidencia, supervisión y residual"


def rie2():
    malos = []
    for f in FILAS:
        p, i, inherente, rp, ri, residual = (int(f[k]) for k in (2, 3, 4, 7, 8, 11))
        if inherente != p * i or residual != rp * ri or residual > inherente or not (1 <= rp <= 3 and 1 <= ri <= 3):
            malos.append(f[0])
    return not malos, f"incoherentes: {malos}" if malos else "residual = P × I y nunca mayor que el inherente"


def existe(evidencia):
    archivo, _, prueba = evidencia.partition("::")
    ruta = RAIZ / archivo
    return ruta.exists() and (not prueba or re.search(rf"^def {re.escape(prueba)}\b", ruta.read_text(encoding="utf-8"), re.M))


def rie3():
    faltan = [e for r in RIESGOS for e in r["evidencia"] if not existe(e)]
    return not faltan, f"no existen: {faltan}" if faltan else "cada evidencia existe"


def rie4():
    limitaciones = leer("docs/limitaciones.md")
    malos = [f[0] for f in FILAS if int(f[11]) >= UMBRAL_LIMITACION
             and (f[10] in ("", "—") or f"## {f[10]}" not in limitaciones)]
    citadas = [f[10] for f in FILAS if f[10] not in ("", "—") and f"## {f[10]}" not in limitaciones]
    return not malos and not citadas, f"sin limitación declarada: {malos + citadas}" if malos or citadas else "los residuales altos tienen su limitación"


def rie5():
    sin = [f[0] for f in FILAS if int(f[11]) >= 3 and len(f[9].split()) < 3]
    return not sin, f"sin supervisión: {sin}" if sin else "los residuales de 3 o más tienen supervisión humana"


def rie6():
    vigente = M == generar()
    return vigente, "coincide con matriz_riesgos.py" if vigente else "corre python matriz_riesgos.py"


def main():
    if not FILAS:
        print("docs/matriz_riesgos.md no tiene filas: corre python matriz_riesgos.py")
        return 1
    return informar([(c, n, *f()) for c, n, f in [
        ("RIE-1", "estructura", rie1), ("RIE-2", "residual coherente", rie2), ("RIE-3", "evidencia", rie3),
        ("RIE-4", "limitaciones", rie4), ("RIE-5", "supervisión", rie5), ("RIE-6", "registro vigente", rie6)]])


if __name__ == "__main__":
    sys.exit(main())
