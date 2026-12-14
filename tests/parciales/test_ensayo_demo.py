"""El ensayo de la demo: evaluación de cada paso, cronómetro y documento de respaldo."""
import ensayo_demo as demo


def resultado(paso, estado, texto, segundos=0.1):
    return {**paso, "respuesta": texto, "obtenido": estado, "segundos": segundos,
            "fallas": demo.evaluar(paso, estado, texto, segundos)}


def test_los_pasos_tienen_lo_necesario():
    for paso in demo.PASOS:
        assert {"id", "titulo", "dices", "servidor", "peticion", "estado", "contiene"} <= set(paso)
        assert paso["servidor"] in demo.PUERTOS
    assert [p["id"] for p in demo.PASOS] == [f"PASO-{i}" for i in range(1, len(demo.PASOS) + 1)]


def test_evaluar_detecta_estado_contenido_y_demora():
    paso = demo.PASOS[0]
    assert demo.evaluar(paso, 200, '{"modelo_activo":"simulado"}', 0.1) == []
    fallas = demo.evaluar(paso, 500, "{}", 3.0)
    assert len(fallas) == 3


def test_el_cronometro_suma_habla_manos_y_servicio():
    resultados = [resultado(p, p["estado"], " ".join(p["contiene"])) for p in demo.PASOS]
    habla, manos, servicio, en_tiempo = demo.tiempo(resultados)
    assert manos == demo.SEGUNDOS_POR_PASO * len(demo.PASOS)
    assert round(servicio, 1) == round(0.1 * len(demo.PASOS), 1)
    assert en_tiempo == (habla + manos + servicio <= demo.MINUTOS_DE_DEMO * 60)


def test_el_respaldo_cambia_si_cambia_una_respuesta():
    base = [resultado(p, p["estado"], " ".join(p["contiene"])) for p in demo.PASOS]
    otro = [dict(r) for r in base]
    otro[0]["respuesta"] = "distinto"
    documento = demo.documento(base)
    assert documento.startswith("# Respaldo de la demo") and "## PASO-1 Servicio vivo" in documento
    assert "Que dices:" in documento and "Peticion: `GET /salud`" in documento
    assert demo.huella(demo.cuerpo_documento(base)) != demo.huella(demo.cuerpo_documento(otro))
