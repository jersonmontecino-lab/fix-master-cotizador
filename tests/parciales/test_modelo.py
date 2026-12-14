import logging

import pytest

from servicio import modelo


def test_por_defecto_es_simulado(monkeypatch):
    monkeypatch.delenv("MODELO", raising=False)
    assert modelo.modo() == "simulado"


def test_clave_de_ejemplo_no_cuenta(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "tu_clave_aqui")
    assert modelo.clave() == ""


def test_real_sin_clave_no_cambia_de_modelo(monkeypatch):
    monkeypatch.setenv("MODELO", "real")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(modelo.ModeloNoDisponible) as e:
        modelo.generar("guia", "sistema", {"pregunta": "x", "fragmentos": []})
    assert "ANTHROPIC_API_KEY" in e.value.motivo


def test_el_registro_no_guarda_la_pregunta(caplog):
    with caplog.at_level(logging.INFO, logger="fixmaster.modelo"):
        modelo.generar("guia", "s", {"pregunta": "pregunta secreta de prueba",
                                     "fragmentos": [{"fuente": "a.txt", "texto": "t"}]})
    assert caplog.records and "pregunta secreta" not in caplog.text
