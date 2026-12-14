"""Revisa el guion de la defensa (docs/defensa.md) contra el proyecto.

Uso: python medir_guion.py
Imprime una línea por regla y «N de M reglas cumplidas». Sale con 0 si se cumplen todas.
"""
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
GUION = RAIZ / "docs" / "defensa.md"
PALABRAS_POR_MINUTO = 130
MINUTOS_MAXIMOS = 8
SECCIONES = 5
TECNOLOGIAS = {
    "fastapi": "requirements.txt", "uvicorn": "requirements.txt", "pydantic": "requirements.txt",
    "reportlab": "requirements.txt", "httpx": "requirements.txt", "anthropic": "requirements.txt",
    "pytest": "requirements-dev.txt", "docker": "Dockerfile", "compose": "compose.yaml",
}
SECRETOS = re.compile(r"sk-ant-[\w-]{10,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}")


def normal(texto):
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sin_tildes.lower()).strip()


def palabras(texto):
    limpio = re.sub(r"`[^`]*`|\|[-: |]+\||[#*>|_]", " ", texto)
    return len(re.findall(r"[\wÀ-ÿ%$.,/]+", limpio))


def secciones(texto):
    """Lista de (titulo, minutos, cuerpo) para cada encabezado de nivel 2."""
    partes = re.split(r"^## +(.+)$", texto, flags=re.M)
    salida = []
    for titulo, cuerpo in zip(partes[1::2], partes[2::2]):
        m = re.search(r"\((\d+(?:[.,]\d+)?) *min\)", titulo)
        salida.append((titulo.strip(), float(m.group(1).replace(",", ".")) if m else None, cuerpo))
    return salida


def cuerpo_de(texto, clave):
    for titulo, _, cuerpo in secciones(texto):
        if clave in normal(titulo):
            return cuerpo
    return ""


def hablado(cuerpo):
    """El texto que se dice en voz alta: sin tablas ni listas de pasos."""
    return "\n".join(l for l in cuerpo.splitlines() if not l.lstrip().startswith(("|", "- PASO")))


def regla_secciones(texto):
    lista = secciones(texto)
    minutos = [m for _, m, _ in lista]
    if len(lista) != SECCIONES or None in minutos:
        return False, f"se esperan {SECCIONES} secciones con sus minutos y hay {len(lista)}"
    total = sum(minutos)
    return total <= MINUTOS_MAXIMOS, f"{len(lista)} secciones, {total:g} de {MINUTOS_MAXIMOS} min"


def regla_palabras(texto):
    excedidas = []
    for titulo, minutos, cuerpo in secciones(texto):
        if minutos and palabras(hablado(cuerpo)) > PALABRAS_POR_MINUTO * minutos:
            excedidas.append(f"{titulo}: {palabras(hablado(cuerpo))} palabras")
    return not excedidas, "; ".join(excedidas) or f"cada sección cabe a {PALABRAS_POR_MINUTO} palabras por minuto"


def documentos():
    return "\n".join(p.read_text(encoding="utf-8") for p in (RAIZ / "docs").glob("*.md")
                     if p.name != "defensa.md")


def regla_identificadores(texto):
    citados = set(re.findall(r"\b(?:RF|RNF|CA|D|LIM|R|PR)-\d{2}\b", texto))
    base = documentos()
    faltan = sorted(i for i in citados if not re.search(rf"\b{re.escape(i)}\b", base))
    if not citados:
        return False, "el guion no cita identificadores del proyecto"
    return not faltan, f"{len(citados)} citados" + (f"; no existen: {', '.join(faltan)}" if faltan else "")


def riesgos_mayores():
    archivo = RAIZ / "docs" / "matriz_riesgos.md"
    if not archivo.exists():
        return []
    filas = []
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        celdas = [c.strip() for c in linea.strip("|").split("|")]
        if celdas and re.fullmatch(r"R-\d{2}", celdas[0]):
            residual = next((int(c) for c in reversed(celdas) if c.isdigit()), 0)
            filas.append((celdas[0], residual))
    if not filas:
        return []
    tope = max(r for _, r in filas)
    return [i for i, r in filas if r == tope]


def regla_riesgos(texto):
    mayores = riesgos_mayores()
    if not mayores:
        return False, "docs/matriz_riesgos.md no tiene filas R-nn con residual"
    faltan = [i for i in mayores if i not in texto]
    return not faltan, f"residual mayor: {', '.join(mayores)}" + (" (no se nombra)" if faltan else "")


def pruebas_recogidas():
    r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=RAIZ,
                       capture_output=True, text=True, errors="replace", timeout=300)
    m = re.search(r"(\d+) tests? collected", r.stdout)
    return int(m.group(1)) if m else None


def regla_cifras(texto):
    m = re.search(r"(\d+) pruebas", texto)
    if not m:
        return False, "el guion no dice cuántas pruebas tiene el proyecto"
    real = pruebas_recogidas()
    return real == int(m.group(1)), f"el guion dice {m.group(1)} pruebas y pytest recoge {real}"


def regla_tecnologias(texto):
    citadas = [t for t in TECNOLOGIAS if re.search(rf"\b{t}\b", normal(texto))]
    faltan = [t for t in citadas if t not in normal((RAIZ / TECNOLOGIAS[t]).read_text(encoding="utf-8"))
              and TECNOLOGIAS[t].endswith(".txt")]
    faltan += [t for t in citadas if not (RAIZ / TECNOLOGIAS[t]).exists()]
    return bool(citadas) and not faltan, f"citadas: {', '.join(citadas)}" + (f"; sin respaldo: {faltan}" if faltan else "")


def regla_diapositivas(texto):
    titulos = [normal(re.sub(r"^\d+\.\s*|\(.*?\)", "", t)) for t, _, _ in secciones(texto)]
    filas = [normal(l) for l in texto.splitlines() if re.match(r"\|\s*\d+\s*\|", l)]
    sin = [t for t in titulos if not any(t in f for f in filas)]
    return bool(filas) and not sin, f"{len(filas)} diapositivas" + (f"; secciones sin diapositiva: {sin}" if sin else "")


def demo_coincide(texto):
    import ensayo_demo
    guion = [normal(t) for t in re.findall(r"^- PASO-\d+ +(.+)$", cuerpo_de(texto, "demo"), flags=re.M)]
    demo = [normal(p["titulo"]) for p in ensayo_demo.PASOS]
    return guion == demo, f"{len(guion)} pasos en el guion y {len(demo)} en ensayo_demo.py"


def regla_pendientes(texto):
    if SECRETOS.search(texto):
        return False, "el guion contiene algo con forma de clave"
    cierre = cuerpo_de(texto, "cierre")
    return "LIM-" in cierre, "el cierre nombra lo pendiente" if "LIM-" in cierre else "el cierre no nombra limitaciones"


REGLAS = [
    ("GUION-1", "secciones y tiempo", regla_secciones),
    ("GUION-2", "palabras", regla_palabras),
    ("GUION-3", "identificadores existen", regla_identificadores),
    ("GUION-4", "riesgos mayores", regla_riesgos),
    ("GUION-5", "cifras", regla_cifras),
    ("GUION-6", "tecnologias", regla_tecnologias),
    ("GUION-7", "diapositivas", regla_diapositivas),
    ("GUION-8", "demo coincide", demo_coincide),
    ("GUION-9", "pendientes y secretos", regla_pendientes),
]


def main():
    if not GUION.exists():
        print("No existe docs/defensa.md")
        return 1
    texto = GUION.read_text(encoding="utf-8")
    cumplidas = 0
    for codigo, nombre, regla in REGLAS:
        ok, detalle = regla(texto)
        cumplidas += ok
        print(f"{'PASA' if ok else 'FALLA'} {codigo} {nombre}: {detalle}")
    print(f"{cumplidas} de {len(REGLAS)} reglas cumplidas")
    return 0 if cumplidas == len(REGLAS) else 1


if __name__ == "__main__":
    sys.exit(main())
