# Informe del Gate 3

- Fecha: 2026-12-13 23:45
- Modo: con Docker
- Huella: afe111b con cambios sin commit
- Puntaje: 99.4 de 100 (umbral 60)
- Nota: 7.0
- Resultado: APRUEBA

## Criterios

| Criterio | Peso | Puntos | Fuentes |
|---|---|---|---|
| C1 Alcance y decisiones | 10 | 10.0 | ficha 100%, decisiones 100% |
| C2 Solución funcionando de punta a punta | 25 | 25.0 | frio 100%, demo 100%, stack 100%, ejecucion 100% |
| C3 Uso responsable de la IA | 15 | 14.4 | mitigaciones 92%, ia 100% |
| C4 Servicio, API y contenedores | 15 | 15.0 | servicio 100%, api_md 100%, dockerfile 100%, compose 100% |
| C5 Pruebas y matriz | 10 | 10.0 | pytest 100%, matriz 100%, parciales 100% |
| C6 Riesgos, secretos y registro | 10 | 10.0 | riesgos 100%, secretos 100%, registro 100% |
| C7 Documentación y transferencia | 5 | 5.0 | readme 100%, transferencia 100% |
| C8 Defensa y demostración | 10 | 10.0 | guion 100%, demo 100%, respaldo 100% |

## No compensables

| Condición | Resultado |
|---|---|
| NC-1 La solución corre de punta a punta | PASA |
| NC-2 El servicio cumple su contrato | PASA |
| NC-3 Demostración en vivo | La confirma el evaluador |
| NC-4 Sin secretos y con datos simulados | PASA |

## Lo que confirma el evaluador

- NC-3: Que la demostracion corra en vivo, en la defensa.
- NC-4: Que los datos del corpus sean simulados.

## Fuentes

| Fuente | Resultado | Cumplido | Primera causa |
|---|---|---|---|
| ficha | PASA | 100% |  |
| decisiones | PASA | 100% |  |
| frio | PASA | 100% |  |
| demo | PASA | 100% |  |
| respaldo | PASA | 100% |  |
| mitigaciones | FALLA | 92% | LIMITE A-08 orden parafraseada sin palabras conocidas (LIM-08) |
| ia | PASA | 100% |  |
| servicio | PASA | 100% |  |
| api_md | PASA | 100% |  |
| dockerfile | PASA | 100% |  |
| compose | PASA | 100% |  |
| pytest | PASA | 100% |  |
| matriz | PASA | 100% |  |
| parciales | PASA | 100% |  |
| riesgos | PASA | 100% |  |
| secretos | PASA | 100% |  |
| readme | PASA | 100% |  |
| transferencia | PASA | 100% |  |
| guion | PASA | 100% |  |
| stack | PASA | 100% |  |
| ejecucion | PASA | 100% |  |
| registro | PASA | 100% |  |

## Entregables

| Entregable | Archivos |
|---|---|
| Codigo y contenedor | [Dockerfile](../Dockerfile), [compose.yaml](../compose.yaml), [servicio/main.py](../servicio/main.py) |
| README tecnico | [README.md](../README.md) |
| Matrices | [docs/matriz_pruebas.md](../docs/matriz_pruebas.md), [docs/matriz_riesgos.md](../docs/matriz_riesgos.md) |
| Demo en vivo | [ensayo_demo.py](../ensayo_demo.py), [docs/demo_respaldo.md](../docs/demo_respaldo.md) |
| Presentacion ejecutiva | [docs/defensa.md](../docs/defensa.md) |

## Lo que este informe no demuestra

- No demuestra que la demostración funcione en vivo frente al evaluador (NC-3).
- No demuestra que otra persona haya instalado el proyecto siguiendo solo el README (LIM-06).
- No mide la calidad de las respuestas del modelo real: la verificación usa el modelo simulado (LIM-07).
- No garantiza que las tiendas sigan publicando sus precios igual mañana (LIM-03).
- La búsqueda de secretos solo reconoce los patrones que conoce.
