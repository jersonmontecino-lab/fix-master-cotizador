"""El cálculo del puntaje del Gate 3 con resultados inventados para la prueba."""
import pytest

import verificar_gate3 as gate
from rubrica_gate3 import CRITERIOS, NO_COMPENSABLES, UMBRAL


def fuente(fraccion, codigo=0):
    return {"fraccion": fraccion, "codigo": codigo}


def test_la_rubrica_suma_cien_y_cada_fuente_existe():
    assert sum(c["peso"] for c in CRITERIOS) == 100
    nombres = {f for c in CRITERIOS for f in c["fuentes"]} | {f for n in NO_COMPENSABLES for f in n["fuentes"]}
    assert nombres <= set(gate.FUENTES)


@pytest.mark.parametrize("texto,codigo,esperado", [
    ("7 de 8 comprobaciones cumplidas", 1, 7 / 8),
    ("8 de 8 comprobaciones cumplidas", 1, 7 / 8),
    ("9 de 9 reglas cumplidas", 0, 1.0),
    ("== 90 passed, 2 failed in 3s ==", 1, 90 / 92),
    ("sin cifras", 0, 1.0),
    ("sin cifras", 1, 0.0),
])
def test_leer_cifras(texto, codigo, esperado):
    assert gate.leer_cifras(texto, codigo) == pytest.approx(esperado)


def test_puntaje_completo_aprueba_con_siete():
    resultados = {n: fuente(1.0) for n in gate.FUENTES}
    puntaje = sum(f["puntos"] for f in gate.puntuar(resultados))
    assert puntaje == pytest.approx(100)
    assert gate.decidir(puntaje, gate.no_compensables_que_fallan(resultados), []) == "APRUEBA"
    assert gate.nota(puntaje) == pytest.approx(7.0)


def test_un_no_compensable_reprueba_aunque_el_puntaje_alcance():
    resultados = {n: fuente(1.0) for n in gate.FUENTES}
    resultados["servicio"] = fuente(0.9, 1)
    puntaje = sum(f["puntos"] for f in gate.puntuar(resultados))
    fallan = gate.no_compensables_que_fallan(resultados)
    assert puntaje > UMBRAL and fallan == ["NC-2"]
    assert gate.decidir(puntaje, fallan, []) == "NO APRUEBA"


def test_sin_docker_queda_provisional_y_sin_evidencia_no_suma():
    resultados = {n: fuente(1.0) for n, (_, docker) in gate.FUENTES.items() if not docker}
    omitidas = [n for n in gate.FUENTES if n not in resultados]
    puntaje = sum(f["puntos"] for f in gate.puntuar(resultados))
    assert gate.decidir(puntaje, gate.no_compensables_que_fallan(resultados), omitidas) == "PROVISIONAL"
    assert gate.puntuar({})[0]["puntos"] == 0


def test_la_nota_es_continua_en_el_umbral():
    assert gate.nota(UMBRAL) == pytest.approx(4.0)
    assert gate.nota(0) == pytest.approx(1.0)
