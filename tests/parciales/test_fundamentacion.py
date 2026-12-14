from servicio.guia import fundamentada

FRAGMENTOS = [{"fuente": "condiciones.txt", "texto": "Se consideraron 60000 pesos diarios por maestro."}]


def test_acepta_cita_y_cifra_del_manual():
    assert fundamentada("El maestro: 60000 pesos diarios [condiciones.txt]", FRAGMENTOS)
    assert fundamentada("El maestro: 60.000 pesos diarios [condiciones.txt]", FRAGMENTOS)


def test_rechaza_sin_cita():
    assert not fundamentada("El maestro cobra 60000 pesos", FRAGMENTOS)


def test_rechaza_fuente_no_recibida():
    assert not fundamentada("Dato [pintura.txt]", FRAGMENTOS)


def test_rechaza_cifra_inventada():
    assert not fundamentada("El maestro cobra 95000 [condiciones.txt]", FRAGMENTOS)
