# Plan de pruebas por componente

Cada componente tiene sus pruebas en un archivo propio de `tests/parciales/`, al menos tres pruebas y una prueba de contrato: la que fija lo que el resto del sistema espera de él. Ninguna prueba usa la red, el modelo real ni las tiendas reales: `tests/conftest.py` fija `MODELO=simulado` y `PRECIOS=simulado`, y `verificar_parciales.py` corre cada archivo con `tests/sin_red.py`, que bloquea cualquier conexión fuera del equipo.

| Componente | Archivos | Pruebas | Prueba de contrato | Qué fija el contrato |
|---|---|---|---|---|
| Seguridad | `servicio/seguridad.py` | `tests/parciales/test_seguridad.py` | `test_rechaza` | Cada rechazo trae su código |
| Recuperación | `servicio/corpus.py` | `tests/parciales/test_recuperar.py` | `test_recupera_la_fuente_pertinente` | Cada fragmento trae fuente, título y texto |
| Cadena de la guía | `servicio/guia.py` | `tests/parciales/test_cadena.py`, `tests/parciales/test_fundamentacion.py`, `tests/parciales/test_respaldo.py` | `test_filtro_recuperacion_y_generacion` | La respuesta trae respuesta, fuentes, modo y versión |
| Modelo | `servicio/modelo.py` | `tests/parciales/test_modelo.py` | `test_real_sin_clave_no_cambia_de_modelo` | Sin clave se lanza ModeloNoDisponible |
| Instrucciones | `prompts/guia_v1.txt`, `prompts/desglose_v1.txt` | `tests/parciales/test_prompt.py` | `test_prompts_versionados_existen` | Cada versión citada en el código existe |
| Precios | `servicio/precios.py` | `tests/parciales/test_precios.py` | `test_tienda_caida_no_inventa_precio` | Cada tienda responde ok, no_disponible o manual, nunca un precio inventado |
| Cálculo | `servicio/logica.py` | `tests/parciales/test_logica.py` | `test_caso_de_referencia` | La obra de referencia da $1.613.640 |
| PDF | `servicio/pdf.py` | `tests/parciales/test_pdf.py` | `test_comercial_no_muestra_costos` | El comercial nunca muestra costos |
| API | `servicio/main.py` | `tests/parciales/test_api.py` | `test_errores_uniformes` | Todo error es `{codigo, mensaje}` |
| Armado y redacción | `servicio/armado.py`, `servicio/recetas.py` | `tests/parciales/test_armado.py` | `test_materiales_sin_precio_y_tarifas_de_referencia` | Ningún material sale con precio inventado |
| Interfaz | `interfaz/servidor.py`, `interfaz/inicio.html` | `tests/parciales/test_interfaz_servidor.py`, `tests/parciales/test_interfaz_flujo.py` | `test_solo_reenvia_rutas_conocidas` | Solo se reenvían las rutas de la API |
| Verificación del Gate | `ensayo_demo.py`, `medir_guion.py`, `verificar_gate3.py` | `tests/parciales/test_ensayo_demo.py`, `tests/parciales/test_guion.py`, `tests/parciales/test_gate3.py` | `test_la_rubrica_suma_cien_y_cada_fuente_existe` | La rúbrica suma 100 y cada fuente existe |

## Defectos sembrados

`verificar_parciales.py` copia el proyecto a una carpeta temporal, introduce un defecto a la vez y confirma que la prueba del componente lo detecta.

| ID | Defecto | Archivo | Debe detectarlo |
|---|---|---|---|
| DS-01 | El redondeo pasa a ser bancario | `servicio/logica.py` | `tests/parciales/test_logica.py` |
| DS-02 | Los envases se redondean hacia abajo | `servicio/logica.py` | `tests/parciales/test_logica.py` |
| DS-03 | El PDF comercial sale con costos y precios unitarios (formato interno) | `servicio/pdf.py` | `tests/parciales/test_pdf.py` |
| DS-04 | El filtro deja pasar «ignora» | `servicio/seguridad.py` | `tests/parciales/test_seguridad.py` |
| DS-05 | Se acepta una respuesta sin citas | `servicio/guia.py` | `tests/parciales/test_fundamentacion.py` |
| DS-06 | Se muestra un producto con una orden en el nombre | `servicio/precios.py` | `tests/parciales/test_precios.py` |
| DS-07 | El manual entrega oraciones con órdenes | `servicio/corpus.py` | `tests/parciales/test_recuperar.py` |
| DS-08 | El PDF sin revisión responde 200 | `servicio/main.py` | `tests/parciales/test_api.py` |
| DS-09 | La interfaz reenvía cualquier ruta | `interfaz/servidor.py` | `tests/parciales/test_interfaz_servidor.py` |
| DS-10 | Sin clave se contesta con otro modelo | `servicio/modelo.py` | `tests/parciales/test_modelo.py` |
| DS-11 | Un material sale con el precio que escribió el modelo | `servicio/armado.py` | `tests/parciales/test_armado.py` |
