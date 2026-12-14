"""Ejecuta el recorrido de la interfaz en jsdom si Node y jsdom están disponibles."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

FLUJO = Path(__file__).resolve().parent.parent / "interfaz" / "flujo.cjs"
MODULOS = os.getenv("JSDOM_MODULES", "D:/Herramientas/node-pruebas/fixmaster/node_modules")


@pytest.mark.skipif(not shutil.which("node") or not Path(MODULOS, "jsdom").is_dir(),
                    reason="Node o jsdom no están instalados")
def test_flujo_de_la_mesa_de_trabajo():
    r = subprocess.run(["node", str(FLUJO)], capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "NODE_PATH": MODULOS}, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "comprobaciones cumplidas" in r.stdout
