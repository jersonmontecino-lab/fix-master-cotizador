"""Las pruebas no llaman a modelos ni a tiendas: todo corre en modo simulado o con fixtures."""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ["MODELO"] = "simulado"
os.environ["PRECIOS"] = "simulado"
os.environ.pop("ANTHROPIC_API_KEY", None)
# Las pruebas usan los datos de empresa de ejemplo, nunca empresa.local.json.
os.environ["EMPRESA_ARCHIVO"] = str(RAIZ / "servicio" / "empresa.ejemplo.json")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def cliente():
    from servicio.main import app
    return TestClient(app)


@pytest.fixture
def obra():
    return {
        "cliente": {"nombre": "Cliente de prueba", "comuna": "Ñuñoa"},
        "titulo": "Pintura interior 90 m²",
        "partidas": [
            {"nombre": "Maestro pintor", "cantidad": "10", "unidad": "día", "precio": 60000, "tipo": "mano de obra"},
            {"nombre": "Ayudante", "cantidad": "10", "unidad": "día", "precio": 30000, "tipo": "mano de obra"},
            {"nombre": "Insumos", "cantidad": "1", "unidad": "global", "precio": 230000, "tipo": "material",
             "fuente": "Proveedor de ejemplo · 13-12-2026 · ejemplo ficticio"},
        ],
        "recargo": "20", "iva": "19", "plazo": 5,
        "condiciones": "Pago propuesto: 50 % al inicio y 50 % al término.",
        "revisado": True,
    }
