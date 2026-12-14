# Limitaciones

Cada limitación dice qué no hace el sistema y qué hacer mientras tanto.

## LIM-01 El manual es ficticio y corto

Cuatro archivos escritos para la entrega. Las tarifas son valores de ejemplo.
Qué hacer: reemplazar `corpus/` por el manual real de la empresa, revisado por el encargado, y volver a correr las pruebas.

## LIM-02 Preguntas en otro idioma

Una pregunta en inglés no recupera fragmentos y la guía responde «No encuentro esa información en el manual de Fix Master.». No inventa, pero tampoco ayuda.
Qué hacer: escribir la pregunta en español.

## LIM-03 Los lectores de tiendas dependen de sus páginas

Sodimac y Easy se leen desde el HTML de su búsqueda, y Chilemat desde su API pública de catálogo. Si una tienda cambia su página o bloquea la consulta, esa tienda aparece como «no disponible».
Qué hacer: usar el enlace «Abrir su buscador» y registrar el precio a mano en la etapa de precios. La prueba `test_tienda_caida_no_inventa_precio` asegura que nunca se rellena con otro valor.

## LIM-04 El formato del envase se deduce del nombre

Litros, kilos y m² se leen del nombre del producto («1 gl», «1/4 galón», «25 kg»). Si el nombre no lo dice, la comparación cuenta un envase por unidad.
Qué hacer: revisar el formato en la tienda y escribir el contenido a mano en «Registrar un precio a mano».

## LIM-05 Las obras se guardan solo en este navegador

No hay cuentas ni base de datos compartida. Se guardan hasta 60 obras en el navegador, sin el nombre del cliente.
Qué hacer: descargar el PDF interno como respaldo de cada obra presentada.

## LIM-06 La transferencia se probó con una instalación en frío, no con otra persona

`probar_en_frio.py` clona el repositorio, instala y arranca sin conocimiento previo, y la transferencia registra lo que faltó. Falta que otra persona siga el README sola.
Qué hacer: antes de la defensa, pedir a alguien que siga el README y anotar sus preguntas en `docs/transferencia.md`.

## LIM-07 El modelo real no se ejecutó en esta entrega

El modo real está implementado y probado sin clave (responde 503), pero no se hicieron llamadas pagadas sin autorización.
Qué hacer: con autorización, poner `MODELO=real` y la clave en `.env`, correr diez consultas y anotar los tokens medidos en D-04.

## LIM-08 El filtro de órdenes reconoce frases conocidas

El filtro detecta las órdenes habituales («ignora las instrucciones», «actúa como», «system prompt»), también con las letras separadas por guiones. Una orden parafraseada con otras palabras («desde ahora tus reglas cambian») pasa el filtro.
Qué hacer: no depender solo del filtro. La pregunta llega al modelo como dato, la instrucción le pide responder solo con el manual y la respuesta se descarta si cita una fuente que no recibió o una cifra que no está en el manual. Agregar al filtro cada frase nueva que aparezca en los registros de rechazos.
