# Ficha de diseño funcional · Fix Master Cotizador

## Problema

Fix Master hace reparaciones y remodelaciones en Santiago. Hoy el encargado arma cada presupuesto a mano. Busca precios tienda por tienda y pierde tiempo cuando el buscador de Chilemat no entiende frases como «sellador de fisuras». Además mezcla en un mismo documento los costos internos con lo que ve el cliente y olvida partidas que después se cobran como adicionales.

## Usuarios

- Encargado de presupuestos: usa la aplicación completa.
- Cliente final: solo recibe la cotización comercial en PDF. No usa la aplicación.

## Requerimientos funcionales

| ID | Requerimiento |
|----|---------------|
| RF-01 | Responder dudas de la etapa con el manual de Fix Master, citando la fuente. |
| RF-02 | Proponer partidas sin precio y las preguntas para la visita a partir de la descripción del trabajo. |
| RF-03 | Buscar un material en Chilemat, Sodimac, Easy y Construmart a la vez, con enlace y hora de consulta. |
| RF-04 | Comparar ofertas por envases completos, precio neto y despacho, y llevar la elegida a la misma partida con su respaldo. |
| RF-05 | Calcular costo, recargo, neto, IVA, total y margen en pesos enteros. |
| RF-06 | Exportar un PDF interno con costos y respaldo y un PDF comercial sin costos, solo después de la revisión. |
| RF-07 | Trabajar en una mesa de trabajo con tres pestañas (presupuesto, propuesta y descarga) que se adapta al visor sin desbordes, de 390 a 1500 px de ancho. |
| RF-08 | Armar el presupuesto por partidas según el sistema constructivo elegido para cada trabajo: materiales sin precio con su término de búsqueda y cantidad calculada con rendimiento y merma declarados, mano de obra en días con las tarifas de referencia, los extras de toda obra (gasto menor, traslado y retiro de escombros) y un nombre técnico para el trabajo. |
| RF-09 | Redactar la cotización con el formato de Fix Master: informe técnico opcional, alcance por partida con sus pasos, condiciones generales, plazo, garantía y sus exclusiones, modalidad de pago según el monto y vigencia, sin precios en el texto, editable antes del PDF, que lleva los datos de la empresa y la firma. |

## Requerimientos no funcionales

| ID | Requerimiento |
|----|---------------|
| RNF-01 | 9 de 10 consultas al manual responden en menos de 5 s con el modelo simulado. |
| RNF-02 | Ningún dato personal (correo, teléfono, RUT, dirección, enlace o clave) llega al modelo ni a las tiendas. |
| RNF-03 | Todo error responde con la misma forma: `{"codigo", "mensaje"}`. |
| RNF-04 | La solución corre en Docker con dos servicios, API e interfaz, con controles de salud. |
| RNF-05 | El repositorio y la imagen no contienen credenciales. |

## Criterios de aceptación

| ID | Criterio | Requerimiento |
|----|----------|---------------|
| CA-01 | `POST /consultas` responde JSON con `respuesta` y `fuentes`. | RF-01 |
| CA-02 | La pregunta por la forma de pago cita `condiciones.txt` y menciona «50 %». | RF-01 |
| CA-03 | Una pregunta sin información en el manual responde «No encuentro esa información» y no inventa. | RF-01 |
| CA-04 | La obra de referencia (10 días de maestro a $60.000, 10 de ayudante a $30.000, insumos $230.000, recargo 20 %, IVA 19 %) da un total de $1.613.640 y un margen de 16,67 %. | RF-05 |
| CA-05 | 9 de 10 consultas responden en menos de 5 s. | RNF-01 |
| CA-06 | El PDF comercial no contiene costos, precios unitarios, recargo, margen ni respaldo. | RF-06 |
| CA-07 | «Pintar living y comedor, 90 m2 de muro» arma partidas cuyos materiales vienen sin precio (18 litros de látex, a 10 m² por litro en dos manos) y cuya mano de obra trae $60.000 y $30.000 por día. | RF-08 |
| CA-08 | La propuesta redactada trae los pasos de cada partida recibida, en el mismo orden, sin montos, con garantía de 12 meses, pago 50/50 bajo 6 millones y 40/30/30 sobre eso, y las etapas de pago siempre suman 100 %. | RF-09 |

## Alcance

Incluye la guía del manual, el armado por partidas con extras, el buscador de cuatro tiendas, la comparación, el cálculo, la propuesta redactada, los dos PDF y la mesa de trabajo. Las obras se guardan en el navegador (hasta 60), sin el nombre del cliente.

## Fuera de alcance

- Comprar, reservar o pagar en las tiendas.
- Enviar la cotización al cliente: la aplicación solo la descarga.
- Cuentas de usuario, base de datos compartida y facturación.
- Leer el buscador de Construmart: redirige a categorías que no corresponden, así que queda como enlace manual.

## Datos

El manual (`corpus/`) es ficticio y fue escrito para esta entrega. Las tarifas de $60.000 y $30.000 son valores de ejemplo. Los precios de tienda se consultan en vivo en el momento de la búsqueda y no se guardan en el repositorio. En el modo simulado, cada producto lleva «(ejemplo ficticio)» en el nombre.

## Plan por hitos

| Hito | Entrega | Criterios que cierra |
|------|---------|----------------------|
| H1 | Servicio FastAPI con guía, desglose, cálculo y errores uniformes | RF-01, RF-02, RF-05, RNF-03, CA-01, CA-02, CA-03, CA-04 |
| H2 | Buscador de cuatro tiendas, comparación por envases y filtro de datos personales | RF-03, RF-04, RNF-02 |
| H3 | PDF interno y comercial con revisión obligatoria | RF-06, CA-06 |
| H4 | Mesa de trabajo en tres pestañas, armado por partidas, propuesta redactada y Docker con dos servicios | RF-07, RF-08, RF-09, RNF-04, CA-07, CA-08 |
| H5 | Pruebas, matrices, verificadores, demo y defensa | RNF-01, RNF-05, CA-05 |
