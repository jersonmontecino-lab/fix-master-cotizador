"""Revisa el Dockerfile y el .dockerignore (DF-1 a DF-7) sin construir la imagen."""
import re
import sys

from comprobaciones import informar, leer

D = leer("Dockerfile")
LINEAS = [l.strip() for l in D.splitlines() if l.strip() and not l.strip().startswith("#")]


def posicion(patron):
    return next((i for i, l in enumerate(LINEAS) if re.search(patron, l, re.I)), None)


def df1():
    m = re.search(r"^FROM\s+(\S+)", D, re.M | re.I)
    imagen = m.group(1) if m else ""
    return bool(re.search(r":\d+(?:\.\d+)*", imagen)) and "latest" not in imagen, imagen


def df2():
    deps, codigo = posicion(r"^RUN .*pip install"), posicion(r"^COPY servicio")
    ok = deps is not None and codigo is not None and deps < codigo and posicion(r"^COPY requirements") < deps
    return ok, "requirements y pip install antes de copiar el código"


def df3():
    return "0.0.0.0" in (LINEAS[-1] if LINEAS else ""), "uvicorn escucha en 0.0.0.0"


def df4():
    usuario, cmd = posicion(r"^USER\s+"), posicion(r"^CMD")
    valor = LINEAS[usuario].split()[1] if usuario is not None else "root"
    return usuario is not None and cmd is not None and usuario < cmd and valor not in ("0", "root"), f"USER {valor}"


def df5():
    malo = re.search(r"^\s*(?:ENV|ARG)\s+\S*(?:KEY|TOKEN|SECRET|PASSWORD)|^\s*COPY\s+\.\s|\.env", D, re.M | re.I)
    return not malo, "sin claves ni COPY ." if not malo else malo.group().strip()


def df6():
    ignora = leer(".dockerignore")
    ok = ".env" in ignora and "__pycache__" in ignora
    return ok, ".env y __pycache__ excluidos" if ok else "falta excluir .env o __pycache__"


def df7():
    return posicion(r"^HEALTHCHECK") is not None, "HEALTHCHECK sobre /salud" if "/salud" in D else ""


def main():
    if not D:
        print("No existe el Dockerfile")
        return 1
    return informar([(c, n, *f()) for c, n, f in [
        ("DF-1", "imagen base con versión fija", df1),
        ("DF-2", "dependencias antes del código", df2),
        ("DF-3", "escucha hacia afuera", df3),
        ("DF-4", "usuario sin privilegios", df4),
        ("DF-5", "sin secretos en la imagen", df5),
        ("DF-6", ".dockerignore con lo sensible", df6),
        ("DF-7", "comprobación de salud", df7),
    ]])


if __name__ == "__main__":
    sys.exit(main())
