"""Las reglas del guion de la defensa con textos pequeños."""
import medir_guion as guion

TEXTO = """# Defensa

## 1. Problema (1 min)
Fix Master arma presupuestos a mano.

## 2. Demostración en vivo (2 min)
- PASO-1 Servicio vivo
- PASO-2 Una respuesta con su fuente

## 3. Cierre (1 min)
Queda LIM-06.
"""


def test_normal_quita_tildes_y_espacios():
    assert guion.normal("  Demostración   EN vivo ") == "demostracion en vivo"


def test_secciones_leen_minutos():
    lista = guion.secciones(TEXTO)
    assert [m for _, m, _ in lista] == [1.0, 2.0, 1.0]


def test_cuerpo_de_busca_por_titulo_normalizado():
    assert "PASO-2" in guion.cuerpo_de(TEXTO, "demo")
    assert guion.cuerpo_de(TEXTO, "presupuesto") == ""


def test_palabras_ignora_tablas_y_marcas():
    assert guion.palabras("| a | b |\n|---|---|\n**Hola** mundo") == 4
    assert "PASO-1" not in guion.hablado(guion.cuerpo_de(TEXTO, "demo"))


def test_regla_de_secciones_exige_cinco():
    ok, detalle = guion.regla_secciones(TEXTO)
    assert not ok and "3" in detalle
