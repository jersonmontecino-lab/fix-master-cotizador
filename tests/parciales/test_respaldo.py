from servicio import guia, modelo


def test_cifra_inventada_cae_al_texto_del_manual(monkeypatch):
    monkeypatch.setattr(modelo, "generar",
                        lambda *a, **k: '{"respuesta": "El maestro cobra 99000 al día [condiciones.txt]"}')
    r = guia.responder("¿Cuánto cobra un maestro por día?")
    assert r["modo"] == "respaldo" and "99000" not in r["respuesta"] and "60000" in r["respuesta"]


def test_fuente_ajena_cae_al_manual(monkeypatch):
    monkeypatch.setattr(modelo, "generar", lambda *a, **k: '{"respuesta": "Paga al contado [otro.txt]"}')
    assert guia.responder("¿Cómo se paga el trabajo?")["modo"] == "respaldo"


def test_json_roto_cae_al_manual(monkeypatch):
    monkeypatch.setattr(modelo, "generar", lambda *a, **k: "esto no es json")
    r = guia.responder("¿Cómo se paga el trabajo?")
    assert r["modo"] == "respaldo" and r["fuentes"][0]["archivo"] == "condiciones.txt"
