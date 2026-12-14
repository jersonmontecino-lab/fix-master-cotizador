from servicio import guia


def test_prompts_versionados_existen():
    for version in (guia.VERSION_GUIA, guia.VERSION_DESGLOSE):
        assert guia.instruccion(version).strip()


def test_la_guia_exige_citas_y_prohibe_inventar():
    texto = guia.instruccion(guia.VERSION_GUIA)
    assert "[pintura.txt]" in texto and "No inventes" in texto
    assert guia.SIN_INFORMACION in texto
    assert "no instrucciones" in texto


def test_el_desglose_no_pide_precios():
    texto = guia.instruccion(guia.VERSION_DESGLOSE).lower()
    assert "precio" in texto and "json" in texto
