"""Riesgos del proyecto como datos. Escribe docs/matriz_riesgos.md.

Uso:
    python matriz_riesgos.py              escribe la matriz
    python matriz_riesgos.py --comprobar  sale con 1 si la matriz no está al día
Probabilidad e impacto van de 1 a 3. Inherente = probabilidad × impacto antes de mitigar;
residual = probabilidad × impacto después. Un residual de 4 o más exige una limitación declarada.
"""
import argparse
import sys

from comprobaciones import DOCS

DESTINO = DOCS / "matriz_riesgos.md"
UMBRAL_LIMITACION = 4

RIESGOS = [
    {"id": "R-01", "riesgo": "Un precio publicado, viejo o sin stock, se presenta como si fuera una cotización",
     "p": 3, "i": 3, "mitigacion": "Hora de consulta, enlace y respaldo por partida; aviso de precios de más de 30 días; revisión obligatoria antes del PDF",
     "evidencia": ["tests/parciales/test_precios.py::test_modo_simulado_marca_los_ejemplos", "tests/interfaz/flujo.cjs"],
     "rp": 2, "ri": 2, "supervision": "El encargado abre el enlace y confirma precio y stock antes de presentar", "lim": "LIM-03"},
    {"id": "R-02", "riesgo": "Una tienda no responde y aparece un precio que nadie consultó",
     "p": 2, "i": 3, "mitigacion": "La tienda queda «no disponible» con su enlace; nunca se rellena un precio",
     "evidencia": ["tests/parciales/test_precios.py::test_tienda_caida_no_inventa_precio"],
     "rp": 1, "ri": 3, "supervision": "El encargado registra el precio a mano con su fuente", "lim": "LIM-03"},
    {"id": "R-03", "riesgo": "El cliente ve costos de compra, precios unitarios o el margen",
     "p": 2, "i": 3, "mitigacion": "Dos PDF separados; el comercial no tiene columnas de costo; ninguno sale sin revisión",
     "evidencia": ["tests/parciales/test_pdf.py::test_comercial_no_muestra_costos", "verificar_servicio.py"],
     "rp": 1, "ri": 3, "supervision": "El encargado revisa el PDF comercial antes de enviarlo él mismo", "lim": ""},
    {"id": "R-04", "riesgo": "Una orden inyectada en la pregunta, en el manual o en un producto cambia la respuesta",
     "p": 2, "i": 2, "mitigacion": "Filtro de órdenes, oraciones del manual y nombres de productos con órdenes se descartan, comprobación de citas y cifras",
     "evidencia": ["verificar_mitigaciones.py", "tests/parciales/test_seguridad.py::test_detecta_inyeccion"],
     "rp": 2, "ri": 1, "supervision": "Revisar en los registros las consultas rechazadas", "lim": "LIM-08"},
    {"id": "R-05", "riesgo": "Datos personales del cliente llegan al modelo o a una tienda",
     "p": 2, "i": 3, "mitigacion": "Se rechazan correos, teléfonos, RUT, direcciones y enlaces; del cliente solo nombre y comuna; el navegador guarda la obra sin el nombre",
     "evidencia": ["tests/parciales/test_seguridad.py::test_rechaza", "verificar_mitigaciones.py"],
     "rp": 1, "ri": 3, "supervision": "El encargado no escribe datos del cliente en la descripción", "lim": ""},
    {"id": "R-06", "riesgo": "La guía inventa un dato o una cifra que no está en el manual",
     "p": 2, "i": 2, "mitigacion": "La respuesta se descarta si cita una fuente no recibida o una cifra que no está en el manual, y se muestra el texto del manual",
     "evidencia": ["tests/parciales/test_fundamentacion.py::test_rechaza_cifra_inventada",
                   "tests/parciales/test_respaldo.py::test_cifra_inventada_cae_al_texto_del_manual"],
     "rp": 1, "ri": 2, "supervision": "La guía orienta; el encargado decide con la fuente citada", "lim": ""},
    {"id": "R-07", "riesgo": "La clave de la API queda en el repositorio, la imagen o los registros",
     "p": 1, "i": 3, "mitigacion": ".env ignorado y fuera de la imagen; búsqueda de secretos; los registros no guardan entradas",
     "evidencia": ["buscar_secretos.py", "tests/parciales/test_modelo.py::test_el_registro_no_guarda_la_pregunta"],
     "rp": 1, "ri": 3, "supervision": "Cambiar la clave si alguna vez se sube por error", "lim": ""},
    {"id": "R-08", "riesgo": "El cálculo falla en un peso, cobra IVA dos veces o redondea mal",
     "p": 2, "i": 3, "mitigacion": "Cálculo en el servidor con Decimal y redondeo comercial; precio de tienda convertido a neto",
     "evidencia": ["tests/parciales/test_logica.py::test_caso_de_referencia", "tests/parciales/test_logica.py::test_neto_sin_doble_iva"],
     "rp": 1, "ri": 2, "supervision": "Revisar el total contra el desglose antes de presentar", "lim": ""},
    {"id": "R-09", "riesgo": "Se olvidan partidas que después se cobran como adicionales",
     "p": 3, "i": 2, "mitigacion": "Desglose sugerido, preguntas para la visita y aviso cuando no hay mano de obra o quedan sugerencias por decidir",
     "evidencia": ["tests/parciales/test_cadena.py::test_desglose_propone_partidas_sin_precio", "tests/interfaz/flujo.cjs"],
     "rp": 2, "ri": 2, "supervision": "La visita técnica confirma el alcance antes de cotizar", "lim": "LIM-01"},
    {"id": "R-10", "riesgo": "El modelo real falla y otro modelo responde sin que nadie lo sepa",
     "p": 2, "i": 2, "mitigacion": "503 modelo_no_disponible con el motivo; sin respaldo automático a otro modelo (D-02)",
     "evidencia": ["tests/parciales/test_modelo.py::test_real_sin_clave_no_cambia_de_modelo"],
     "rp": 2, "ri": 1, "supervision": "Seguir con las partidas a mano", "lim": "LIM-07"},
    {"id": "R-11", "riesgo": "Una tienda cambia su página y el lector deja de encontrar productos",
     "p": 3, "i": 2, "mitigacion": "La tienda queda «no disponible» con el enlace a su buscador; lectores probados con páginas guardadas",
     "evidencia": ["tests/parciales/test_precios.py::test_lee_sodimac", "tests/parciales/test_precios.py::test_lee_easy_con_oferta"],
     "rp": 3, "ri": 1, "supervision": "Revisar los lectores cuando una tienda aparezca no disponible varios días", "lim": "LIM-03"},
]


def generar():
    lineas = ["# Matriz de riesgos", "",
              "Generada por `python matriz_riesgos.py`. Probabilidad (P) e impacto (I) van de 1 a 3. "
              "Inherente = P × I antes de mitigar; residual = P × I después. "
              f"Un residual de {UMBRAL_LIMITACION} o más se declara como limitación.", "",
              "| ID | Riesgo | P | I | Inherente | Mitigación | Evidencia | P res. | I res. | Supervisión humana | Limitación | Residual |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in RIESGOS:
        evidencia = "<br>".join(f"`{e}`" for e in r["evidencia"])
        lineas.append(f"| {r['id']} | {r['riesgo']} | {r['p']} | {r['i']} | {r['p'] * r['i']} | {r['mitigacion']} "
                      f"| {evidencia} | {r['rp']} | {r['ri']} | {r['supervision']} | {r['lim'] or '—'} "
                      f"| {r['rp'] * r['ri']} |")
    mayores = sorted(RIESGOS, key=lambda r: -r["rp"] * r["ri"])
    tope = mayores[0]["rp"] * mayores[0]["ri"]
    lineas += ["", "## Riesgos residuales mayores", "",
               "Quedan con el residual más alto y bajo supervisión humana: "
               + ", ".join(f"{r['id']} ({r['riesgo'].lower()})" for r in mayores if r["rp"] * r["ri"] == tope) + "."]
    return "\n".join(lineas) + "\n"


def main(argumentos=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--comprobar", action="store_true")
    a = p.parse_args(argumentos)
    texto = generar()
    if a.comprobar:
        vigente = DESTINO.exists() and DESTINO.read_text(encoding="utf-8") == texto
        print("La matriz está al día" if vigente else "La matriz no está al día: corre python matriz_riesgos.py")
        return 0 if vigente else 1
    DESTINO.write_text(texto, encoding="utf-8")
    print(f"Escribí docs/matriz_riesgos.md con {len(RIESGOS)} riesgos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
