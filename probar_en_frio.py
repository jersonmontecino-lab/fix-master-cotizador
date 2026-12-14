"""Instalación en frío: copia limpia, entorno nuevo, pruebas, arranque y una consulta (FRIO-1 a FRIO-5).

Clona el repositorio (o, si aún no tiene commits, copia lo que git subiría) en una carpeta
temporal, crea un entorno virtual nuevo, instala, corre las pruebas, arranca la API y hace
una consulta. Guarda los tiempos en docs/salidas/frio.json. No usa claves.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from comprobaciones import DOCS, RAIZ, informar

BASE_TEMPORAL = Path("D:/Herramientas/tmp") if Path("D:/Herramientas").exists() else None
CACHE_PIP = Path("D:/Herramientas/pip-cache")
WINDOWS = os.name == "nt"


def entorno_limpio():
    entorno = {k: v for k, v in os.environ.items()
               if k not in ("ANTHROPIC_API_KEY", "VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME")}
    entorno.update(MODELO="simulado", PRECIOS="simulado", PYTHONUTF8="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    if CACHE_PIP.exists():
        entorno["PIP_CACHE_DIR"] = str(CACHE_PIP)
    return entorno


def copiar(destino):
    tiene_commits = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=RAIZ,
                                   capture_output=True).returncode == 0
    if tiene_commits:
        r = subprocess.run(["git", "clone", "--quiet", str(RAIZ), str(destino)], capture_output=True, text=True)
        return r.returncode == 0, "git clone del último commit"
    lista = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=RAIZ,
                           capture_output=True, text=True).stdout.split("\n")
    for nombre in filter(None, lista):
        (destino / nombre).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(RAIZ / nombre, destino / nombre)
    return True, "copia de lo que git subiría (el repositorio aún no tiene commits)"


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def esperar(url, tope=30):
    limite = time.time() + tope
    while time.time() < limite:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                return r.status
        except OSError:
            time.sleep(0.3)
    return 0


def main():
    if BASE_TEMPORAL:
        BASE_TEMPORAL.mkdir(parents=True, exist_ok=True)
    carpeta = Path(tempfile.mkdtemp(prefix="frio-", dir=BASE_TEMPORAL))
    destino = carpeta / "fix-master-cotizador"
    destino.mkdir()
    entorno = entorno_limpio()
    tiempos, resultados, proceso = {}, [], None
    try:
        inicio = time.perf_counter()
        ok, como = copiar(destino)
        sobrantes = [p.name for p in destino.rglob("*") if p.name == ".env" or p.name == "__pycache__"]
        resultados.append(("FRIO-1", "clon limpio", ok and not sobrantes,
                           como + (f"; sobran {sobrantes}" if sobrantes else "")))
        tiempos["copia"] = time.perf_counter() - inicio

        inicio = time.perf_counter()
        venv = destino / ".venv"
        python = venv / ("Scripts/python.exe" if WINDOWS else "bin/python")
        pasos = [[sys.executable, "-m", "venv", str(venv)],
                 [str(python), "-m", "pip", "install", "-q", "-r", "requirements-dev.txt"]]
        instalado = all(subprocess.run(p, cwd=destino, env=entorno, capture_output=True).returncode == 0
                        for p in pasos)
        tiempos["instalacion"] = time.perf_counter() - inicio
        resultados.append(("FRIO-2", "instalación", instalado, f"{tiempos['instalacion']:.0f} s"))

        inicio = time.perf_counter()
        r = subprocess.run([str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=destino, env=entorno,
                           capture_output=True, text=True, errors="replace", timeout=240) if instalado else None
        tiempos["pruebas"] = time.perf_counter() - inicio
        ultima = r.stdout.strip().splitlines()[-1] if r and r.stdout.strip() else "no corrió"
        resultados.append(("FRIO-3", "pruebas", bool(r) and r.returncode == 0, ultima))

        inicio = time.perf_counter()
        puerto = puerto_libre()
        proceso = subprocess.Popen([str(python), "-m", "uvicorn", "servicio.main:app", "--port", str(puerto)],
                                   cwd=destino, env=entorno, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL) if instalado else None
        arranco = bool(proceso) and esperar(f"http://127.0.0.1:{puerto}/salud") == 200
        tiempos["arranque"] = time.perf_counter() - inicio
        resultados.append(("FRIO-4", "arranque", arranco, f"/salud respondió en {tiempos['arranque']:.1f} s"
                           if arranco else "no respondió"))

        respuesta = {}
        if arranco:
            peticion = urllib.request.Request(
                f"http://127.0.0.1:{puerto}/consultas", method="POST",
                data=json.dumps({"pregunta": "¿Cómo se paga el trabajo?"}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(peticion, timeout=10) as r:
                respuesta = json.loads(r.read().decode("utf-8"))
        fuentes = [f["archivo"] for f in respuesta.get("fuentes", [])]
        resultados.append(("FRIO-5", "consulta", "condiciones.txt" in fuentes, f"fuentes {fuentes}"))
    finally:
        if proceso:
            proceso.terminate()
            proceso.wait(timeout=10)
        shutil.rmtree(carpeta, ignore_errors=True)
    tiempos["total"] = sum(tiempos.values())
    salida = DOCS / "salidas" / "frio.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps({"fecha": time.strftime("%Y-%m-%d %H:%M"),
                                  "tiempos": {k: round(v, 1) for k, v in tiempos.items()},
                                  "resultados": {c: bool(ok) for c, _, ok, _ in resultados}}, indent=2),
                      encoding="utf-8")
    print(f"Tiempo total desde la copia hasta la primera consulta: {tiempos['total'] / 60:.1f} min")
    return informar(resultados)


if __name__ == "__main__":
    sys.exit(main())
