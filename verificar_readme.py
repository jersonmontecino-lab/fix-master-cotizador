"""Revisa el README técnico (README-1 a README-8)."""
import re
import subprocess
import sys
import urllib.parse

from comprobaciones import RAIZ, informar, leer

R = leer("README.md")
SECCIONES = ["qué hace", "requisitos", "instalación", "configuración", "arranque", "puertos", "pruebas",
             "estructura", "decisiones y limitaciones", "seguridad y secretos"]
VARIABLES = ["MODELO", "ANTHROPIC_API_KEY", "MODELO_CLAUDE", "PRECIOS", "PUERTO_API", "PUERTO_INTERFAZ",
             "API_INTERNA"]


def bloques():
    return "\n".join(re.findall(r"```\w*\n(.*?)```", R, re.S))


def r1():
    titulos = [t.lower() for t in re.findall(r"^## (.+)$", R, re.M)]
    faltan = [s for s in SECCIONES if s not in titulos]
    return not faltan, f"faltan: {faltan}" if faltan else f"{len(SECCIONES)} secciones"


def r2():
    filas = {l.split("|")[1].strip(" `") for l in R.splitlines() if l.startswith("| `")}
    faltan = [v for v in VARIABLES if v not in filas]
    return not faltan, f"faltan: {faltan}" if faltan else f"{len(VARIABLES)} variables con su uso"


def r3():
    codigo = bloques()
    faltan = [c for c in ("pip install -r requirements-dev.txt", "python -m pytest", "python iniciar.py",
                          "docker compose up") if c not in codigo]
    return not faltan, f"faltan: {faltan}" if faltan else "instalar, probar, arrancar y Docker"


def r4():
    rotos = []
    for destino in re.findall(r"\]\(([^)#]+)\)", R):
        if not re.match(r"https?://", destino) and not (RAIZ / urllib.parse.unquote(destino)).exists():
            rotos.append(destino)
    for ruta in re.findall(r"^\| `([\w/.-]+)` \|", R, re.M):
        if "/" in ruta and not (RAIZ / ruta).exists():
            rotos.append(ruta)
    return not rotos, f"no existen: {rotos}" if rotos else "cada ruta citada existe"


def r5():
    compose = leer("compose.yaml")
    puertos = re.findall(r":-(\d+)\}:", compose)
    faltan = [p for p in puertos if p not in R]
    return bool(puertos) and not faltan, f"publicados {puertos}"


def r6():
    menciona = ".env" in R and "git ignora" in R and ".env.example" in R
    filtra = re.search(r"sk-ant-[A-Za-z0-9_-]{8,}", R)
    return menciona and not filtra, "explica dónde va la clave y no trae ninguna"


def r7():
    docker = re.search(r"FROM\s+python:(\d+\.\d+)", leer("Dockerfile"))
    version = docker.group(1) if docker else "?"
    return f"Python {version}" in R, f"Dockerfile usa {version}"


def r8():
    m = re.search(r"(\d+) pruebas", R)
    r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=RAIZ,
                       capture_output=True, text=True, errors="replace", timeout=300)
    recogidas = re.search(r"(\d+) tests? collected", r.stdout)
    real = int(recogidas.group(1)) if recogidas else None
    return bool(m) and real == int(m.group(1)), f"README dice {m.group(1) if m else '?'}, pytest recoge {real}"


def main():
    if not R:
        print("No existe README.md")
        return 1
    return informar([(c, n, *f()) for c, n, f in [
        ("README-1", "secciones", r1), ("README-2", "variables", r2), ("README-3", "comandos", r3),
        ("README-4", "rutas", r4), ("README-5", "puertos", r5), ("README-6", "secretos", r6),
        ("README-7", "versión de Python", r7), ("README-8", "pruebas", r8)]])


if __name__ == "__main__":
    sys.exit(main())
