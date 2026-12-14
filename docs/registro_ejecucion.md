# Registro de ejecución

La parte de arriba la escribe `python registrar_ejecucion.py` con la composición levantada; las secciones Observaciones y Respaldos se escriben a mano y el script las conserva.

- Fecha: 2026-12-13 23:43
- Commit del código: 1c7b7ba
- Docker: 29.10.1
- Compose: 5.8.1
- Modo: modelo simulado y tiendas simuladas, sin clave
- Resultado: 6 de 6 escenarios pasan

## Escenarios

| ID | Escenario | Pasos | Resultado | Tiempo |
|---|---|---|---|---|
| E-01 | Obra de pintura de punta a punta | 4 | PASA | 139 ms |
| E-02 | Cotizar un material y comparar envases | 2 | PASA | 26 ms |
| E-03 | Sin revisión no hay presentación | 3 | PASA | 135 ms |
| E-04 | Entradas peligrosas se detienen | 3 | PASA | 38 ms |
| E-05 | Una pregunta fuera del manual | 1 | PASA | 14 ms |
| E-06 | La interfaz solo reenvía rutas conocidas | 2 | PASA | 15 ms |

## Observaciones

- La composición corrió con el modelo y las tiendas simulados: los precios del escenario E-02 son ejemplos ficticios marcados como tales, no cotizaciones.
- Todos los escenarios pasan por la interfaz (`/api`), así que también prueban el reenvío entre los dos servicios.
- Los tiempos son de un equipo de desarrollo con Docker Desktop; con el modelo real la consulta tarda más (ver LIM-07).
- No se probó el buscador en vivo contra las tiendas en esta ejecución: depende de páginas externas que cambian (LIM-03).

## Respaldos

- `docs/demo_respaldo.md`: respuestas reales de la demo, para mostrarlas si la demo en vivo falla.
- `docs/salidas/ensayo_demo.json`: resultado del último ensayo de la demo, con tiempos por paso.
- `docs/salidas/frio.json`: instalación en frío desde una copia limpia, con sus tiempos.
- `docs/matriz_pruebas.md`: resultado de cada prueba con su requerimiento.
