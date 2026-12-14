# Bitácora de ajustes

Cada vez que un escenario o una prueba falló, qué se ajustó y dónde. Los escenarios están en `escenarios.py`.

| Fecha | Escenario | Qué falló | Ajuste | Archivo |
|---|---|---|---|---|
| 2026-12-13 | E-02 | «1/4 galón» se leía como 15 litros y «20x30 cm» como mililitros | Fracciones en el formato y sin unidades de largo | `servicio/precios.py` |
| 2026-12-13 | E-01 | «¿Cómo se paga el trabajo?» respondía con el archivo de pintura | Sinónimos de pago y «trabajo» como palabra vacía | `servicio/corpus.py` |
| 2026-12-13 | E-04 | Un cuerpo que no era UTF-8 respondía un error en inglés | Error uniforme `entrada_invalida` en español | `servicio/main.py` |
| 2026-12-13 | E-01 | Una sola partida mal formada hacía fallar todo el desglose | Validación partida por partida, máximo 8 | `servicio/guia.py` |
| 2026-12-13 | E-04 | Un término de búsqueda con una orden llegaba a las tiendas | Rechazo `entrada_rechazada` antes de buscar | `servicio/precios.py` |
| 2026-12-13 | E-04 | Una oración del manual con una orden podía llegar al modelo | Las oraciones con órdenes se descartan al leer el manual | `servicio/corpus.py` |
| 2026-12-13 | E-01 | La obra de la demo no traía condiciones y respondía 422 | Condiciones de pago en la obra de referencia | `ensayo_demo.py` |

Resultado vigente: 6 de 6 escenarios pasan.
