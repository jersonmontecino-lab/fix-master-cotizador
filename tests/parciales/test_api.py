import json

def test_salud(cliente):
    """La salud responde ok con el modo del modelo y de los precios."""
    r = cliente.get("/salud")
    assert r.status_code == 200 and r.json()["modelo_activo"] == "simulado"
    assert r.headers["X-Consulta"]


def test_consulta_con_fuente(cliente):
    r = cliente.post("/consultas", json={"pregunta": "¿Cómo se paga el trabajo?"})
    assert r.status_code == 200 and r.json()["fuentes"][0]["archivo"] == "condiciones.txt"


def test_desglose(cliente):
    """El desglose propone partidas sin precio y preguntas para la visita."""
    r = cliente.post("/desglose", json={"descripcion": "Pintar 90 m² y reparar fisuras"})
    assert r.status_code == 200 and r.json()["partidas"]


def test_precios_simulados(cliente):
    r = cliente.post("/precios", json={"material": "cemento 25 kg"})
    assert r.status_code == 200 and len(r.json()["tiendas"]) == 4


def test_compras(cliente):
    """26 kg en sacos de 25 kg son 2 envases y su costo."""
    r = cliente.post("/compras", json={"necesito": "26", "contenido": "25", "precio_envase": 5000, "despacho": 0})
    assert r.json()["envases"] == 2


def test_presupuesto(cliente, obra):
    """La obra de referencia da un total de $1.613.640."""
    assert cliente.post("/presupuestos", json=obra).json()["total"] == 1613640


def test_pdf_exige_revision(cliente, obra):
    r = cliente.post("/presupuestos/pdf", json={**obra, "revisado": False})
    assert r.status_code == 409 and r.json()["codigo"] == "falta_revision"


def test_pdf_comercial_exige_cliente(cliente, obra):
    r = cliente.post("/presupuestos/pdf?tipo=comercial", json={**obra, "cliente": {"nombre": "", "comuna": ""}})
    assert r.status_code == 422 and r.json()["codigo"] == "falta_cliente"


def test_pdf(cliente, obra):
    """El PDF comercial revisado se descarga como application/pdf."""
    r = cliente.post("/presupuestos/pdf?tipo=comercial", json=obra)
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


def test_errores_uniformes(cliente):
    casos = [
        (cliente.get("/nada"), 404, "no_encontrado"),
        (cliente.put("/salud"), 405, "metodo_no_permitido"),
        (cliente.post("/consultas", json={"pregunta": "a@b.cl"}), 422, "datos_personales"),
        (cliente.post("/consultas", json={"pregunta": "hola", "extra": 1}), 422, "entrada_invalida"),
        (cliente.post("/consultas", content=b"{mal", headers={"Content-Type": "application/json"}), 422, "entrada_invalida"),
    ]
    for r, estado, codigo in casos:
        assert r.status_code == estado and set(r.json()) == {"codigo", "mensaje"} and r.json()["codigo"] == codigo


def test_modelo_real_sin_clave_responde_503(cliente, monkeypatch):
    monkeypatch.setenv("MODELO", "real")
    r = cliente.post("/consultas", json={"pregunta": "¿Qué reviso antes de pintar?"})
    assert r.status_code == 503 and r.json()["codigo"] == "modelo_no_disponible"


def test_host_ajeno_rechazado():
    from fastapi.testclient import TestClient
    from servicio.main import app
    assert TestClient(app, base_url="http://malicioso.cl").get("/salud").status_code == 400


def test_armado_y_redaccion_por_la_api(cliente):
    """/armado devuelve partidas con ítems y /redaccion la propuesta por partida."""
    a = cliente.post("/armado", json={"descripcion": "Pintar dormitorio de 30 m2"}).json()
    assert a["partidas"] and a["partidas"][0]["items"] and a["extras"]
    cuerpo = {"titulo": "Pintura de dormitorio", "comuna": "Ñuñoa", "plazo": 2,
              "partidas": [{"nombre": p["nombre"], "descripcion": p["descripcion"], "items": p["items"]} for p in a["partidas"]]}
    r = cliente.post("/redaccion", json=cuerpo)
    assert r.status_code == 200 and len(r.json()["alcance"]) == len(a["partidas"])


def test_redaccion_rechaza_entradas_invalidas(cliente):
    """Sin partidas o con etiquetas HTML, /redaccion responde 422 con la forma uniforme."""
    for cuerpo in ({"titulo": "Obra", "partidas": []},
                   {"titulo": "<b>Obra</b>", "partidas": [{"nombre": "A"}]}):
        r = cliente.post("/redaccion", json=cuerpo)
        assert r.status_code == 422 and set(r.json()) == {"codigo", "mensaje"}


def test_empresa_y_armado_con_sistema(cliente):
    """/empresa prellena firmante y maestro sin datos bancarios; /armado acepta el sistema elegido."""
    e = cliente.get("/empresa").json()
    assert e["firmante"] and e["cargo"] and "numero_cuenta" not in e and "rut" not in e
    a = cliente.post("/armado", json={"descripcion": "Cambiar piso del living, 30 m2",
                                      "sistemas": {"piso": "porcelanato"}}).json()
    assert a["trabajos"][0]["sistema"] == "porcelanato" and a["titulo"]
    malo = cliente.post("/armado", json={"descripcion": "Piso 30 m2", "sistemas": {"piso": "<b>"}})
    assert malo.status_code == 422


def test_calculo_de_material(cliente):
    """/calculo devuelve la lista de compra de una labor, con cantidades y supuestos, sin precios."""
    r = cliente.post("/calculo", json={"descripcion": "Pintar fachada", "superficie": 60}).json()
    pintura = next(m for m in r["materiales"] if m["nombre"] == "Pintura elastomérica exterior")
    assert pintura["cantidad"] == 12 and pintura["unidad"] == "litro" and r["dias_maestro"] == 2
    assert "precio" not in json.dumps(r["materiales"]) and r["supuestos"]
