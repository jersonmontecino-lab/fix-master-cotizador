"""Arranca la API y la interfaz en este equipo, sin Docker.

    python iniciar.py                      # API en 8000, interfaz en 8080
    python iniciar.py --api 8023 --interfaz 8024

Lee la configuración solo de las variables de entorno o del archivo .env de esta
carpeta; nunca busca claves en otros proyectos. Ctrl+C detiene ambos servicios.
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def cargar_env():
    archivo = RAIZ / ".env"
    if not archivo.is_file():
        return
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.lstrip().startswith("#"):
            nombre, valor = linea.split("=", 1)
            os.environ.setdefault(nombre.strip(), valor.strip())


def main():
    opciones = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    opciones.add_argument("--api", type=int, default=8000)
    opciones.add_argument("--interfaz", type=int, default=8080)
    a = opciones.parse_args()
    cargar_env()
    entorno = {**os.environ, "API_INTERNA": f"http://127.0.0.1:{a.api}", "PYTHONUTF8": "1"}
    uvicorn = [sys.executable, "-m", "uvicorn", "--host", "127.0.0.1"]
    procesos = [
        subprocess.Popen(uvicorn + ["servicio.main:app", "--port", str(a.api)], cwd=RAIZ, env=entorno),
        subprocess.Popen(uvicorn + ["interfaz.servidor:app", "--port", str(a.interfaz)], cwd=RAIZ, env=entorno),
    ]
    print(f"Interfaz: http://127.0.0.1:{a.interfaz}   API: http://127.0.0.1:{a.api}/docs", flush=True)
    try:
        while all(p.poll() is None for p in procesos):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procesos:
            p.terminate()


if __name__ == "__main__":
    main()
