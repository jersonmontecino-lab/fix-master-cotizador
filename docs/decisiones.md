# Decisiones

Cada decisión dice qué se eligió, qué se descartó y qué cuesta.

## D-01 API e interfaz en dos servicios

- Contexto: el navegador no debe hablar directo con el modelo ni con las tiendas.
- Decisión: la API (`servicio/`) hace todo el trabajo. La interfaz (`interfaz/servidor.py`) entrega la página y reenvía `/api/*` a la API por su nombre interno, `http://api:8000`, y solo para las rutas conocidas.
- Alternativas: una sola aplicación que sirva página y API. Se descartó porque mezcla la superficie pública con la lógica y no permite revisar cada servicio por separado.
- Consecuencias: dos contenedores con su control de salud. La interfaz arranca solo cuando la API está sana.

## D-02 Sin cambio silencioso de modelo

- Contexto: si el modelo real no está disponible, una respuesta de otro modelo podría parecer igual de confiable.
- Decisión: con `MODELO=real` y sin clave, o si el proveedor falla, la API responde 503 `modelo_no_disponible` y explica el motivo. Nunca contesta con otro modelo sin avisar.
- Alternativas: caer al modelo simulado. Se descartó porque el usuario no sabría qué respondió.
- Consecuencias: la interfaz muestra el motivo y permite seguir con las partidas a mano.

## D-03 Recuperación por términos y no vectorial

- Contexto: el manual tiene cuatro archivos cortos.
- Decisión: recuperar por términos (sin tildes, singular y plural, sinónimos de obra) y puntuar oración por oración.
- Alternativas: una base vectorial con embeddings. Se descartó porque agrega un servicio y una dependencia de pago para un corpus de menos de 3.000 caracteres, y su resultado es más difícil de explicar.
- Consecuencias: preguntas en otro idioma no recuperan nada (LIM-02). Si el manual crece a decenas de documentos, esta decisión se revisa.

## D-04 Modelo simulado por defecto y costo del modelo real

- Contexto: la demo y las pruebas no pueden depender de la red ni gastar créditos.
- Decisión: `MODELO=simulado` por defecto. El modo real usa la API de Anthropic con `claude-opus-5-5`, configurable con `MODELO_CLAUDE`, con pensamiento adaptativo y esfuerzo bajo: la tarea es redactar desde fragmentos cortos.
- Alternativas: el modo real por defecto, descartado porque cada prueba gastaría créditos y la demo dependería de la red; o un modelo más barato fijo, que queda disponible cambiando `MODELO_CLAUDE` sin tocar el código. Tampoco se activó el respaldo automático del proveedor hacia otro modelo cuando rechaza una consulta: contradice D-02, así que un rechazo se informa como 503.
- Costo estimado con los precios vigentes al 13-12-2026 (US$4 por millón de tokens de entrada y US$20 por millón de salida): una consulta envía cerca de 450 tokens (instrucción de 922 caracteres más tres fragmentos) y recibe hasta 500 entre razonamiento y respuesta, unos US$0,012 por consulta, o US$1,20 cada 100 consultas. `claude-sonnet-5-5` costaría la mitad (US$2 y US$10). Es una estimación por caracteres y no una medición: el modo real no se ejecutó en esta entrega para no gastar créditos sin autorización (LIM-07).
- Consecuencias: el registro de cada llamada guarda los tokens de entrada y salida para medir el costo real cuando se active.

## D-05 Un precio en vivo no es una cotización

- Contexto: el precio de una tienda cambia, puede no tener stock y viene con IVA.
- Decisión: cada resultado muestra la hora de consulta y el enlace al producto. La comparación convierte a neto, cuenta envases completos y suma el despacho. Al elegir una oferta, la partida guarda su respaldo (tienda, fecha, formato, precio publicado y SKU). Construmart queda como búsqueda manual.
- Alternativas: completar los precios faltantes con un promedio. Se descartó: un precio faltante nunca se rellena con un valor inventado.
- Consecuencias: la revisión avisa las partidas sin respaldo y los precios de más de 30 días.

## D-06 Cálculo en el servidor con pesos enteros

- Contexto: los decimales de punto flotante producen diferencias de un peso.
- Decisión: el servidor calcula con `Decimal` y redondeo comercial (0,5 sube) por partida, recargo e IVA. El navegador solo muestra lo que devuelve el servidor.
- Alternativas: calcular en el navegador. Se descartó porque el PDF y la pantalla podrían no coincidir.
- Consecuencias: cada cambio en una partida invalida el cálculo y la revisión.

## D-07 Dos documentos y revisión obligatoria

- Contexto: el cliente no debe ver costos de compra, precios unitarios ni margen.
- Decisión: el PDF comercial muestra solo los trabajos, cantidades, neto, IVA y total. El PDF interno agrega precios, costos, recargo, margen y una página de respaldo. Ninguno se exporta sin marcar la revisión. Del cliente solo se pide el nombre y la comuna.
- Alternativas: un solo PDF con columnas ocultas. Se descartó porque un error de impresión expondría los costos.
- Consecuencias: el PDF comercial exige el nombre del cliente y nunca se envía solo: se descarga.
