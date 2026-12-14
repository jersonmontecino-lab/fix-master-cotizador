"""Revisa el plan de pruebas por componente (PAR-1 a PAR-5) y siembra defectos para
confirmar que cada uno se detecta. No usa la red."""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from comprobaciones import RAIZ, filas_de_tabla, informar, leer

PLAN = leer("docs/plan_pruebas.md")
DEFECTOS = {
    "DS-01": ("servicio/logica.py", "rounding=ROUND_HALF_UP))", 'rounding="ROUND_HALF_EVEN"))'),
    "DS-02": ("servicio/logica.py", 'rounding="ROUND_CEILING"', 'rounding="ROUND_FLOOR"'),
    "DS-03": ("servicio/pdf.py", "    if comercial:\n        return cotizacion(obra)", "    if False:\n        return cotizacion(obra)"),
    "DS-04": ("servicio/seguridad.py", 'r"ignora|', 'r"'),
    "DS-05": ("servicio/guia.py", "    if not citadas or not citadas <= recibidas:", "    if False:"),
    "DS-06": ("servicio/precios.py", '                or es_inyeccion(f["nombre"]) or ', "                or "),
    "DS-07": ("servicio/corpus.py", "if o.strip() and not es_inyeccion(o)]", "if o.strip()]"),
    "DS-08": ("servicio/main.py", 'return error(409, "falta_revision"', 'return error(200, "falta_revision"'),
    "DS-09": ("interfaz/servidor.py", "    if ruta not in RUTAS:", "    if False:"),
    "DS-10": ("servicio/modelo.py", '        raise ModeloNoDisponible("falta ANTHROPIC_API_KEY")',
              '        return \'{"respuesta": "otro modelo"}\', {"entrada": 0, "salida": 0}'),
    "DS-11": ("servicio/armado.py", "            item.precio = None  # el precio", "            pass  # el precio"),
}
COPIAR = ["servicio", "interfaz", "corpus", "prompts", "tests", "ensayo_demo.py", "medir_guion.py",
          "verificar_gate3.py", "rubrica_gate3.py", "comprobaciones.py", "docs"]


def componentes():
    return filas_de_tabla(PLAN, lambda c: c not in ("Componente", "ID") and not c.startswith("DS-"))


def pytest(*args, cwd=RAIZ):
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args], cwd=cwd,
                          capture_output=True, text=True, errors="replace", timeout=240)


def par1():
    filas = componentes()
    faltan = [a for f in filas for a in re.findall(r"`([\w/.-]+)`", f[1] + " " + f[2]) if not (RAIZ / a).exists()]
    return len(filas) >= 5 and not faltan, f"{len(filas)} componentes" + (f"; no existen: {faltan}" if faltan else " con sus archivos")


def par2():
    malos = []
    for f in componentes():
        archivos = re.findall(r"`([\w/.-]+\.py)`", f[2])
        texto = "\n".join(leer(a) for a in archivos)
        pruebas = re.findall(r"^def (test_\w+)", texto, re.M)
        if len(pruebas) < 3 or f[3].strip("`") not in pruebas:
            malos.append(f"{f[0]} ({len(pruebas)} pruebas)")
    return not malos, f"sin 3 pruebas o sin contrato: {malos}" if malos else "cada componente con 3 o más y su contrato"


def par3():
    archivos = sorted({a for f in componentes() for a in re.findall(r"`(tests/[\w/.-]+\.py)`", f[2])})
    solos = [a for a in archivos if pytest("-p", "tests.sin_red", a).returncode != 0]
    return not solos, f"fallan solos o sin red: {solos}" if solos else f"{len(archivos)} archivos pasan solos y sin red"


def par4():
    r = pytest("-p", "tests.sin_red")
    ultima = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    return r.returncode == 0, ultima


def par5():
    carpeta = Path(tempfile.mkdtemp(prefix="defectos-"))
    no_detectados = []
    try:
        for nombre in COPIAR:
            origen = RAIZ / nombre
            if origen.is_dir():
                shutil.copytree(origen, carpeta / nombre, ignore=shutil.ignore_patterns("__pycache__", "salidas"))
            elif origen.exists():
                shutil.copy2(origen, carpeta / nombre)
        filas = {f[0]: f for f in filas_de_tabla(PLAN, lambda c: c.startswith("DS-"))}
        for codigo, (archivo, buscar, poner) in DEFECTOS.items():
            destino = carpeta / archivo
            original = destino.read_text(encoding="utf-8")
            if original.count(buscar) != 1 or codigo not in filas:
                no_detectados.append(f"{codigo} (no se pudo sembrar)")
                continue
            destino.write_text(original.replace(buscar, poner), encoding="utf-8")
            prueba = re.search(r"`(tests/[\w/.-]+\.py)`", filas[codigo][-1]).group(1)
            if pytest("-x", prueba, cwd=carpeta).returncode == 0:
                no_detectados.append(codigo)
            destino.write_text(original, encoding="utf-8")
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    return not no_detectados, f"sin detectar: {no_detectados}" if no_detectados else f"{len(DEFECTOS)} de {len(DEFECTOS)} defectos detectados"


def main():
    if not PLAN:
        print("No existe docs/plan_pruebas.md")
        return 1
    return informar([(c, n, *f()) for c, n, f in [
        ("PAR-1", "plan con componentes y archivos", par1),
        ("PAR-2", "3 o más pruebas y una de contrato", par2),
        ("PAR-3", "pruebas aisladas", par3),
        ("PAR-4", "las pruebas pasan", par4),
        ("PAR-5", "cada defecto fue detectado", par5)]])


if __name__ == "__main__":
    sys.exit(main())
