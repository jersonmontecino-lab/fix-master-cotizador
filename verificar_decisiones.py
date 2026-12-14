"""Revisa decisiones, costos, limitaciones y que el README y la transferencia las usen (DEC-1 a DEC-7)."""
import re
import sys

from comprobaciones import informar, leer

DEC = leer("docs/decisiones.md")
LIM = leer("docs/limitaciones.md")
README = leer("README.md")


def bloques(texto, prefijo):
    partes = re.split(rf"^## ({prefijo}-\d{{2}})\b.*$", texto, flags=re.M)
    return dict(zip(partes[1::2], partes[2::2]))


def dec1():
    decisiones = bloques(DEC, "D")
    incompletas = [d for d, c in decisiones.items()
                   if not all(k in c for k in ("Contexto:", "Decisión:", "Alternativas:", "Consecuencias:"))]
    return len(decisiones) >= 5 and not incompletas, f"{len(decisiones)} decisiones" + (f"; incompletas: {incompletas}" if incompletas else "")


def dec2():
    costo = re.search(r"US\$\s?\d+(?:,\d+)?", DEC)
    fecha = re.search(r"\d{2}-\d{2}-\d{4}", DEC)
    modelo = re.search(r"claude-[a-z0-9-]+", DEC)
    return bool(costo and fecha and modelo), "precio por token con fecha y modelo" if costo and fecha else "falta el costo con su fecha"


def dec3():
    citadas = set(re.findall(r"\bD-\d{2}\b", README))
    return "docs/decisiones.md" in README and len(citadas) >= 3, f"cita {sorted(citadas)}"


def dec4():
    return len(bloques(LIM, "LIM")) >= 3, f"{len(bloques(LIM, 'LIM'))} limitaciones"


def dec5():
    sin = [l for l, c in bloques(LIM, "LIM").items() if "Qué hacer:" not in c]
    return not sin, f"sin «Qué hacer»: {sin}" if sin else "cada una dice qué hacer mientras tanto"


def dec6():
    faltan = [l for l in bloques(LIM, "LIM") if l not in README]
    return not faltan, f"el README no lista: {faltan}" if faltan else "el README las lista todas"


def dec7():
    transferencia = leer("docs/transferencia.md")
    usa = re.findall(r"\b(?:D|LIM)-\d{2}\b", transferencia)
    return bool(usa), f"la transferencia cita {sorted(set(usa))}" if usa else "la transferencia no cita decisiones ni limitaciones"


def main():
    return informar([(c, n, *f()) for c, n, f in [
        ("DEC-1", "decisiones", dec1), ("DEC-2", "costos reales", dec2), ("DEC-3", "README cita", dec3),
        ("DEC-4", "limitaciones", dec4), ("DEC-5", "limitaciones útiles", dec5),
        ("DEC-6", "README las lista", dec6), ("DEC-7", "transferencia", dec7)]])


if __name__ == "__main__":
    sys.exit(main())
