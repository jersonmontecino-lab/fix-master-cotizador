# Fix Master Cotizador

**[Ver la demostración de Fix Master · 1 minuto](https://raw.githubusercontent.com/jersonmontecino-lab/fix-master-cotizador/0c3673b6207cd8b91de42cdfc6e598161df3898d/docs/demostracion-fix-master-60s.mp4)** · [Descargar el MP4](https://github.com/jersonmontecino-lab/fix-master-cotizador/raw/0c3673b6207cd8b91de42cdfc6e598161df3898d/docs/demostracion-fix-master-60s.mp4)

El video muestra cómo cotizar la pintura de 90 m², consultar las condiciones de pago y generar el PDF para el cliente. El asistente usa un modelo simulado y consulta precios en tiendas. Al final se muestra cómo continuar a mano si falta la clave del modelo real.

Herramienta interna para armar presupuestos de obra de Fix Master, una empresa de reparaciones y remodelaciones de Santiago. Funciona como una mesa de trabajo: el encargado describe el trabajo como se lo pidió el cliente y la IA arma el presupuesto por partidas, con los materiales y sus cantidades (rendimiento y merma declarados), la mano de obra en días con las tarifas de referencia y los extras de toda obra (gasto menor, traslado, retiro de escombros). Cada material se cotiza en Chilemat, Sodimac, Easy y Construmart con un clic, el total queda siempre a la vista, la IA redacta la cotización con el formato de las que Fix Master envía a sus clientes y se entregan dos PDF, uno interno con costos y respaldo y otro comercial sin costos. El manual de la empresa (doce temas ficticios) responde dudas citando la fuente. La pantalla se adapta de 390 a 1500 px de ancho sin desbordes.

Es el proyecto de especialización del módulo 1 en su versión aplicada a un caso propio. El alcance, los requerimientos y los criterios de aceptación están en [la ficha de diseño funcional](docs/ficha_diseno_funcional.md).

## Qué hace

| Parte de la pantalla | Qué hace el sistema |
|---|---|
| Obra y armado | Con la descripción del trabajo, la IA arma el presupuesto por partidas (`POST /armado`): materiales sin precio con su cantidad, mano de obra en días con las tarifas de referencia, extras de toda obra y las preguntas para la visita. Nombra el trabajo con lenguaje técnico (no copia la frase escrita) y ofrece el sistema constructivo de cada trabajo (piso SPC, flotante o porcelanato; tabique de volcanita o ladrillo; pintura interior, exterior o de recintos húmedos, entre otros): al cambiarlo se rearman las partidas. Seis ejemplos de un clic (pintura, baño adaptado, cerámica, piso, techumbre, enchufes). |
| Partidas | Hasta 60 ítems editables, agrupados por partida, con cantidad, unidad, precio, subtotal y una calculadora de m² con merma. Cada partida y cada extra se puede incluir o dejar fuera. |
| Precios en tiendas | Busca el material en Chilemat, Sodimac, Easy y Construmart a la vez (`POST /precios`), marca el mejor precio por unidad y, al usar una oferta, la convierte en envases completos y guarda la tienda, el enlace y la hora. |
| Calcular material | Describe una labor y su superficie y devuelve cuánto material necesita (`POST /calculo`): cantidades con rendimiento y merma declarados, en envases completos, días de maestro de referencia y supuestos, con el sistema constructivo editable. Cada material se busca en las tiendas con un clic y la lista se agrega al presupuesto como partida. |
| Preguntar al manual | Responde dudas con el manual de doce temas y cita la fuente (`POST /consultas`). Toma solo la fuente que mejor responde, una pregunta repetida no se duplica y las respuestas anteriores se pliegan al abrir otra. |
| Total | Siempre a la vista: costo, margen, neto, IVA, total y abono del 50 %, confirmados por el servidor (`POST /presupuestos`). |
| Propuesta | Con el formato de las cotizaciones de Fix Master (`POST /redaccion`): informe técnico de evaluación opcional a partir de lo observado en la visita, alcance por partida con sus pasos, condiciones generales, plazo, garantía con lo que no cubre, modalidad de pago según el monto (50/50 o 40/30/30, editable) y vigencia. Todo editable. |
| Revisar y descargar | Vista del cliente sin costos, lista de control y PDF comercial o interno (`POST /presupuestos/pdf`), solo después de marcar la revisión. El comercial lleva encabezado de la empresa, cliente, fecha, maestro y ayudantes, valor total (y por partida si se pide), datos de transferencia y la firma. |

## Cómo está hecho

Dos servicios:

- **API** (`servicio/`): FastAPI. Contiene la guía del manual, el desglose, el buscador de tiendas, el cálculo y los PDF. El modelo de lenguaje se usa solo para redactar la respuesta de la guía y proponer partidas; los precios y el cálculo nunca pasan por él.
- **Interfaz** (`interfaz/`): una página HTML y un servidor pequeño que la entrega y reenvía `/api/*` a la API, solo para las rutas conocidas. El navegador nunca habla con el modelo ni con las tiendas.

El detalle de cada ruta, con sus campos y ejemplos, está en [docs/api.md](docs/api.md). Las decisiones de diseño están en [docs/decisiones.md](docs/decisiones.md).

## Requisitos

- Python 3.14 (la misma versión de la imagen `python:3.14-slim`).
- Docker 29 con Compose v2, para correr los dos servicios en contenedores.
- Node 24 con `jsdom`, solo para la prueba que recorre la interfaz. Sin Node, esa prueba se omite.

## Instalación

```powershell
git clone <url-del-repositorio> fix-master-cotizador
cd fix-master-cotizador
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
```

En Linux o macOS: `source .venv/bin/activate` y `cp .env.example .env`.

## Configuración

Todas las variables tienen un valor por defecto que funciona sin clave y sin llamadas al modelo.

| Variable | Valor por defecto | Para qué sirve |
|---|---|---|
| `MODELO` | `simulado` | `simulado` responde con el manual sin llamadas externas. `real` usa la API de Anthropic. |
| `ANTHROPIC_API_KEY` | vacía | Solo con `MODELO=real`, y debe ser la clave propia de quien lo ejecuta, cargada en su entorno. Si falta, la guía, el armado y la redacción responden 503 `modelo_no_disponible` y no cambian de modelo. |
| `MODELO_CLAUDE` | `claude-opus-5-5` | Modelo que usa el modo real. |
| `PRECIOS` | `vivo` | `vivo` consulta las tiendas. `simulado` devuelve productos marcados «(ejemplo ficticio)». |
| `PUERTO_API` | `8000` | Puerto publicado de la API en Docker. |
| `PUERTO_INTERFAZ` | `8080` | Puerto publicado de la interfaz en Docker. |
| `API_INTERNA` | `http://127.0.0.1:8000` | Dirección de la API que usa la interfaz. En Docker es `http://api:8000`. |
| `EMPRESA_ARCHIVO` | `empresa.local.json` si existe, si no `servicio/empresa.ejemplo.json` | Datos que firman la cotización: razón social, dirección, teléfonos, RUT, cuenta para transferencias, firmante, maestro, garantía y vigencia. |

## Arranque

En el equipo, sin Docker:

```powershell
python iniciar.py
```

Abre la interfaz en http://127.0.0.1:8080. La documentación interactiva de la API queda en http://127.0.0.1:8000/docs. Para otros puertos: `python iniciar.py --api 8023 --interfaz 8024`.

Con Docker:

```powershell
docker compose up -d --build --wait
docker compose ps
docker compose down
```

La interfaz arranca solo cuando la API pasa su control de salud.

## Puertos

| Servicio | Puerto | Ruta de salud |
|---|---|---|
| API | 8000 | `GET /salud` |
| Interfaz | 8080 | `GET /` |

Los dos se publican solo en `127.0.0.1`. Dentro de Docker, la interfaz llega a la API por `http://api:8000`.

## Pruebas

```powershell
python -m pytest -q
```

El proyecto tiene 135 pruebas, todas sin red: el modelo y las tiendas corren simulados y los lectores de tiendas se prueban con páginas guardadas. El plan está en [docs/plan_pruebas.md](docs/plan_pruebas.md) y el resultado de cada prueba con el requerimiento que cubre, en [docs/matriz_pruebas.md](docs/matriz_pruebas.md).

## Verificación del Gate 3

```powershell
python verificar_gate3.py --con-docker --escribir
```

Corre cada verificador del proyecto, levanta y baja la composición, calcula el puntaje con [la rúbrica](rubrica_gate3.py) y escribe [docs/gate3.md](docs/gate3.md). Necesita libres los puertos 8000, 8001 y 8080; si están ocupados, cámbialos con `PUERTO_API`, `PUERTO_INTERFAZ` y `DEMO_PUERTO_BASE` (por ejemplo `8030`, `8090` y `8040`).

| Verificador | Qué revisa |
|---|---|
| `verificar_ficha_completa.py` | Ficha con requerimientos, criterios trazables y plan por hitos |
| `verificar_decisiones.py` | Decisiones, costos, limitaciones y que este README las cite |
| `probar_en_frio.py` | Copia limpia, instalación, pruebas, arranque y una consulta |
| `ensayo_demo.py` | Los siete pasos de la demostración, cronometrados |
| `verificar_mitigaciones.py` | Ataques de inyección, casos benignos y fugas |
| `verificar_servicio.py` | Criterios de aceptación CA-01 a CA-06 |
| `generar_api_md.py --comprobar` | Que docs/api.md esté al día |
| `verificar_dockerfile.py`, `verificar_entrega.py` | Imagen y composición |
| `verificar_matriz.py`, `verificar_parciales.py` | Matriz de pruebas y pruebas por componente |
| `verificar_riesgos.py`, `buscar_secretos.py` | Matriz de riesgos y credenciales |
| `verificar_readme.py`, `verificar_transferencia.py` | Este README y la transferencia |
| `medir_guion.py` | Guion de la defensa |
| `verificar_stack.py`, `verificar_ejecucion.py`, `verificar_registro.py` | Composición en marcha, escenarios y registro |

## Estructura

| Ruta | Contenido |
|---|---|
| `servicio/` | API: guía, desglose, precios, cálculo y PDF |
| `interfaz/` | Página guiada y servidor que reenvía a la API |
| `corpus/` | Manual de Fix Master (ficticio, escrito para la entrega) |
| `prompts/` | Instrucciones versionadas del modelo |
| `tests/` | Pruebas por componente y recorrido de la interfaz |
| `docs/` | Ficha, decisiones, limitaciones, API, matrices, registro y defensa |

## Decisiones y limitaciones

Las decisiones D-01 a D-07 explican por qué hay dos servicios, por qué no hay cambio silencioso de modelo (D-02), por qué la recuperación es por términos (D-03), cuánto costaría el modo real (D-04) y por qué un precio en vivo no es una cotización (D-05). Están en [docs/decisiones.md](docs/decisiones.md).

Lo que el sistema no hace bien todavía está en [docs/limitaciones.md](docs/limitaciones.md):

- LIM-01: el manual es ficticio y corto.
- LIM-02: una pregunta en otro idioma no encuentra fuente.
- LIM-03: los lectores de tiendas dependen de sus páginas.
- LIM-04: el formato del envase se deduce del nombre del producto.
- LIM-05: las obras se guardan solo en el navegador.
- LIM-06: la transferencia se probó con una instalación en frío, no con otra persona.
- LIM-07: el modo real con el modelo no se ejecutó en esta entrega.
- LIM-08: el filtro de órdenes reconoce frases conocidas.

## Seguridad y secretos

- La clave va solo en `.env`, que git ignora y que la imagen no copia. `.env.example` lleva las claves vacías.
- Ningún texto con correo, teléfono, RUT, dirección, enlace o clave llega al modelo ni a las tiendas.
- Los registros guardan ruta, estado y duración, nunca la pregunta ni la clave.
- Del cliente solo se pide el nombre y la comuna.
- Los datos reales de la empresa (RUT, cuenta bancaria, dirección) van en `empresa.local.json`, que git ignora y la imagen no copia. El repositorio lleva `servicio/empresa.ejemplo.json` con datos de ejemplo; las pruebas y Docker usan ese. `GET /empresa` entrega solo firmante, cargo, maestro, garantía y vigencia, nunca los datos bancarios.
- `python buscar_secretos.py` revisa los archivos que git subiría sin abrir nunca `.env`.

Los riesgos, su mitigación y lo que queda bajo supervisión humana están en [docs/matriz_riesgos.md](docs/matriz_riesgos.md).
