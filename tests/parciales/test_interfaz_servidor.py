from fastapi.testclient import TestClient

from interfaz import servidor


def test_entrega_la_pagina_con_politica_de_contenido():
    r = TestClient(servidor.app).get("/")
    assert r.status_code == 200 and "Content-Security-Policy" in r.text and "Partidas" in r.text


def test_solo_reenvia_rutas_conocidas():
    r = TestClient(servidor.app).get("/api/admin")
    assert r.status_code == 404 and r.json()["codigo"] == "no_encontrado"


def test_api_caida_responde_claro(monkeypatch):
    monkeypatch.setattr(servidor, "API", "http://127.0.0.1:9")
    r = TestClient(servidor.app).get("/api/salud")
    assert r.status_code == 502 and r.json()["codigo"] == "api_no_disponible"


def test_entrega_solo_las_fuentes_de_la_marca():
    cliente = TestClient(servidor.app)
    assert cliente.get("/fuentes/montserrat-700.woff2").headers["content-type"] == "font/woff2"
    assert cliente.get("/fuentes/..%2Fservidor.py").status_code == 404
