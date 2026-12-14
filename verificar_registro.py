"""Revisa el registro de ejecución contra la composición en marcha (REG-1 a REG-6)."""
import re
import sys

from buscar_secretos import PATRONES
from comprobaciones import RAIZ, filas_de_tabla, informar, leer
from ejecutar_escenarios import base_por_defecto, ejecutar
from registrar_ejecucion import MANUALES, PENDIENTE, commit_del_codigo

R = leer("docs/registro_ejecucion.md")
FILAS = filas_de_tabla(R, lambda c: re.fullmatch(r"E-\d{2}", c))


def seccion(nombre):
    m = re.search(rf"^## {nombre}\n(.*?)(?=^## |\Z)", R, re.S | re.M)
    return m.group(1).strip() if m else ""


def reg1():
    campos = all(f"- {c}:" in R for c in ("Fecha", "Commit del código", "Docker", "Resultado"))
    ok = campos and bool(FILAS) and all(seccion(n) or n not in MANUALES for n in ["Escenarios", *MANUALES])
    return ok, f"{len(FILAS)} escenarios y las secciones {', '.join(MANUALES)}"


def reg2():
    cortas = [n for n in MANUALES if PENDIENTE in seccion(n) or len(seccion(n).split()) < 20]
    return not cortas, f"por escribir: {cortas}" if cortas else "observaciones y respaldos escritos a mano"


def reg3():
    registrado = re.search(r"- Commit del código: (\S+)", R)
    actual = commit_del_codigo()
    ok = bool(registrado) and registrado.group(1) == actual and actual != "sin commit"
    return ok, f"registrado {registrado.group(1) if registrado else '?'}, código actual {actual}"


def reg4():
    declarado = re.search(r"- Resultado: (\d+) de (\d+) escenarios", R)
    en_tabla = (sum(f[3] == "PASA" for f in FILAS), len(FILAS))
    ahora = ejecutar(base_por_defecto())
    corrida = (sum(r["ok"] for r in ahora), len(ahora))
    ok = bool(declarado) and (int(declarado.group(1)), int(declarado.group(2))) == en_tabla == corrida
    return ok, f"declarado {declarado.groups() if declarado else '?'}, tabla {en_tabla}, corrida actual {corrida}"


def reg5():
    respaldos = seccion("Respaldos")
    citados = re.findall(r"`([\w/.-]+\.\w+)`", respaldos)
    ok = "docs/demo_respaldo.md" in citados and all((RAIZ / c).exists() for c in citados)
    return ok, f"declara {citados}"


def reg6():
    hallados = [t for t, p in PATRONES.items() if re.search(p, R)]
    return not hallados, f"posibles secretos: {hallados}" if hallados else "sin credenciales"


def main():
    if not R:
        print("No existe docs/registro_ejecucion.md: corre python registrar_ejecucion.py con la composición levantada")
        return 1
    return informar([(c, n, *f()) for c, n, f in [
        ("REG-1", "estructura", reg1), ("REG-2", "secciones manuales escritas", reg2),
        ("REG-3", "commit vigente", reg3), ("REG-4", "cifras coherentes con la tabla", reg4),
        ("REG-5", "respaldos declarados", reg5), ("REG-6", "sin secretos", reg6)]])


if __name__ == "__main__":
    sys.exit(main())
