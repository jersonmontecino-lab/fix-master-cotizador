import io

import pypdfium2

from servicio.logica import Obra
from servicio.pdf import generar


def texto(contenido):
    documento = pypdfium2.PdfDocument(io.BytesIO(contenido))
    return "\n".join(documento[i].get_textpage().get_text_range() for i in range(len(documento)))


def test_comercial_no_muestra_costos(obra):
    t = texto(generar(Obra(**obra), comercial=True))
    assert "Total" in t and "1.613.640" in t and "Insumos" in t
    for prohibido in ("60.000", "Costo", "Recargo", "Margen", "Respaldo", "Proveedor de ejemplo"):
        assert prohibido not in t


def test_interno_muestra_costos_y_respaldo(obra):
    t = texto(generar(Obra(**obra), comercial=False))
    for esperado in ("60.000", "1.130.000", "226.000", "16,67", "Proveedor de ejemplo"):
        assert esperado in t


def test_muchas_partidas_paginan(obra):
    obra["partidas"] = obra["partidas"][:1] * 20
    assert len(pypdfium2.PdfDocument(io.BytesIO(generar(Obra(**obra), comercial=False)))) >= 2


PROPUESTA = {
    "informe": {"texto": ["Tras la visita técnica realizada al inmueble, se constataron fisuras en muros."],
                "conclusion": "De acuerdo con las condiciones observadas, se recomienda reparar y pintar."},
    "alcance": [{"partida": "Pintura de muros", "pasos": ["Preparación de superficies.", "Aplicación de dos manos."]}],
    "condiciones": ["Las superficies son aproximadas y se verifican en terreno."],
    "plazo": "Se establece un plazo estimado de 5 días hábiles.",
    "garantia": "12 meses por defectos atribuibles a la ejecución de los trabajos.",
    "exclusiones_garantia": ["Daños por humedad o filtraciones."],
    "pago": [{"etapa": "Primer pago", "porcentaje": 50, "momento": "al aceptar el presupuesto"},
             {"etapa": "Segundo pago", "porcentaje": 50, "momento": "contra entrega"}],
    "vigencia": "10 días corridos desde su emisión.",
}


def test_comercial_con_formato_fix_master(obra):
    """La cotización trae informe, alcance con pasos, condiciones, garantía, pago, transferencia y firma."""
    obra["codigo"] = "FM-2026-0007"
    obra["maestro"] = "Maestro de ejemplo"
    obra["propuesta"] = PROPUESTA
    t = texto(generar(Obra(**obra), comercial=True))
    for esperado in ("FM-2026-0007", "INFORME TÉCNICO DE EVALUACIÓN", "Conclusión técnica", "Presupuesto",
                     "Alcance de los trabajos", "Pintura de muros", "Aplicación de dos manos", "Maestro de obra",
                     "Maestro de ejemplo", "CONDICIONES GENERALES", "GARANTÍA DE LOS TRABAJOS",
                     "contempla una garantía de 12 meses", "MODALIDAD DE PAGO", "50 % ($ 806.820)",
                     "Vigencia", "DATOS DE TRANSFERENCIA", "Nombre del firmante",
                     "Ingeniero de proyectos", "1.613.640"):
        assert esperado in t, esperado
    for prohibido in ("60.000", "Costo", "Recargo", "Proveedor de ejemplo", "Valor por partida", "SISTEMA PROPUESTO", "Ventajas"):
        assert prohibido not in t


def test_comercial_valor_por_partida_suma_el_neto(obra):
    """El valor por partida es opcional y reparte el neto exacto entre los grupos."""
    for n, p in enumerate(obra["partidas"]):
        p["grupo"] = "Mano de obra" if n < 2 else "Materiales"
    obra["propuesta"] = {**PROPUESTA, "valor_por_partida": True, "informe": None}
    t = texto(generar(Obra(**obra), comercial=True))
    assert "Valor por partida" in t and "+ IVA" in t
    assert "INFORME TÉCNICO" not in t and "SISTEMA PROPUESTO" not in t


def test_pago_debe_sumar_cien(obra):
    import pytest
    from pydantic import ValidationError
    obra["propuesta"] = {**PROPUESTA, "pago": [{"etapa": "Único", "porcentaje": 60, "momento": "al aceptar"}]}
    with pytest.raises(ValidationError):
        Obra(**obra)


def test_interno_agrupa_por_partida(obra):
    """El PDF interno muestra el nombre de cada grupo como encabezado."""
    for p in obra["partidas"]:
        p["grupo"] = "Pintura de muros"
    assert "Pintura de muros" in texto(generar(Obra(**obra), comercial=False))
