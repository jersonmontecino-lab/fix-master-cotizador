"""Revisa la ficha de diseño funcional (FICHA-1 a FICHA-6)."""
import re
import sys

from comprobaciones import filas_de_tabla, informar, leer

F = leer("docs/ficha_diseno_funcional.md")
SECCIONES = ["problema", "usuarios", "requerimientos funcionales", "requerimientos no funcionales",
             "criterios de aceptación", "alcance", "fuera de alcance", "datos", "plan por hitos"]


def ids(prefijo):
    return [f[0] for f in filas_de_tabla(F, lambda c: re.fullmatch(rf"{prefijo}-\d{{2}}", c))]


def seccion(nombre):
    partes = re.split(r"^## +(.+)$", F, flags=re.M)
    return next((c for t, c in zip(partes[1::2], partes[2::2]) if t.strip().lower() == nombre), "")


def f1():
    titulos = [t.strip().lower() for t in re.findall(r"^## (.+)$", F, re.M)]
    faltan = [s for s in SECCIONES if s not in titulos]
    return not faltan, f"faltan: {faltan}" if faltan else f"{len(SECCIONES)} secciones"


def f2():
    rf, rnf = ids("RF"), ids("RNF")
    return len(rf) >= 5 and len(rnf) >= 3, f"{len(rf)} funcionales y {len(rnf)} no funcionales"


def f3():
    requisitos = set(ids("RF")) | set(ids("RNF"))
    filas = filas_de_tabla(F, lambda c: re.fullmatch(r"CA-\d{2}", c))
    sueltos = [f[0] for f in filas if not set(re.findall(r"RN?F-\d{2}", f[-1])) & requisitos]
    return len(filas) >= 5 and not sueltos, f"{len(filas)} criterios" + (f"; sin requisito: {sueltos}" if sueltos else ", cada uno con su requisito")


def f4():
    cubiertos = set(re.findall(r"RN?F-\d{2}", seccion("criterios de aceptación") + seccion("plan por hitos")))
    faltan = [r for r in ids("RF") + ids("RNF") if r not in cubiertos]
    return not faltan, f"sin criterio ni hito: {faltan}" if faltan else "cada requerimiento tiene criterio o hito"


def f5():
    hitos = seccion("plan por hitos")
    faltan = [c for c in ids("CA") if c not in hitos]
    return not faltan and bool(hitos), f"criterios sin hito: {faltan}" if faltan else "cada criterio cierra en un hito"


def f6():
    datos = seccion("datos").lower()
    ok = "ficticio" in datos and ("simulado" in datos or "ejemplo" in datos)
    return ok, "declara qué datos son ficticios" if ok else "falta declarar el origen de los datos"


def main():
    if not F:
        print("No existe docs/ficha_diseno_funcional.md")
        return 1
    return informar([(c, n, *f()) for c, n, f in [
        ("FICHA-1", "secciones", f1), ("FICHA-2", "requerimientos", f2), ("FICHA-3", "criterios trazables", f3),
        ("FICHA-4", "requerimientos cubiertos", f4), ("FICHA-5", "plan por hitos", f5),
        ("FICHA-6", "origen de los datos", f6)]])


if __name__ == "__main__":
    sys.exit(main())
