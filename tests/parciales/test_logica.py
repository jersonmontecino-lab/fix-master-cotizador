from decimal import Decimal

import pytest
from pydantic import ValidationError

from servicio.logica import Obra, calcular, costo_efectivo, envases, neto_desde_publicado, pesos


def test_caso_de_referencia(obra):
    r = calcular(Obra(**obra))
    assert r == {"importes": [600000, 300000, 230000], "costo": 1130000, "recargo": 226000,
                 "neto": 1356000, "impuesto": 257640, "total": 1613640, "margen": 16.67,
                 "abono": 806820}


def test_redondeo_comercial():
    assert pesos(Decimal("10.5")) == 11 and pesos(Decimal("10.49")) == 10


def test_envases_completos_y_despacho():
    assert envases(26, 25) == 2
    assert costo_efectivo(Decimal("26"), Decimal("25"), 5000, 3000) == \
        {"envases": 2, "compra": 10000, "despacho": 3000, "total": 13000}
    with pytest.raises(ValueError):
        envases(0, 25)


def test_neto_sin_doble_iva():
    assert neto_desde_publicado(5990) == 5034
    assert neto_desde_publicado(5034, incluye_iva=False) == 5034


@pytest.mark.parametrize("cambio", [
    {"partidas": []},
    {"recargo": "-1"},
    {"plazo": 0},
    {"titulo": "<b>x</b>"},
    {"cliente": {"nombre": "Ana", "direccion": "x"}},
    {"partidas": [{"nombre": "x", "cantidad": "1", "unidad": "día", "precio": 0}]},
    {"partidas": [{"nombre": "x", "cantidad": "1", "unidad": "día", "precio": 1}] * 61},
])
def test_rechaza_obras_invalidas(obra, cambio):
    with pytest.raises(ValidationError):
        Obra(**{**obra, **cambio})
