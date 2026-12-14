# Evaluación del cotizador Fix Master

[Informe del Gate 3](gate3.md) · [Registro de Docker](registro_ejecucion.md) · [Presentación](presentacion_defensa.pptx) · [Guion](defensa.md)

## Inicio en PowerShell

Con Docker Desktop iniciado, ejecuta estos comandos desde una carpeta de trabajo.

~~~powershell
git clone https://github.com/jersonmontecino-lab/fix-master-cotizador.git
Set-Location fix-master-cotizador
$env:MODELO = 'simulado'
$env:PRECIOS = 'simulado'
$env:ANTHROPIC_API_KEY = ''
$env:PUERTO_API = '8030'
$env:PUERTO_INTERFAZ = '8090'
docker compose up -d --build --wait
~~~

Abre http://127.0.0.1:8090 y pregunta al manual «¿Cómo se paga el trabajo?». Comprueba que cita las condiciones de pago. Para comprobar el servicio visita http://127.0.0.1:8030/salud. La prueba usa datos ficticios, sin consultar tiendas ni consumir créditos de IA.

Al terminar, ejecuta `docker compose down` desde la carpeta del cotizador.

## Alcance de la prueba

El verificador local obtuvo 99,4 de 100 sobre el código afe111b. La ejecución actualizó el registro de Docker antes de generar el informe. La limitación A-08 sigue documentada en [limitaciones](limitaciones.md). La defensa en vivo y la calificación corresponden al evaluador.


El código probado localmente como `afe111b` se publicó con el mismo árbol de archivos en [esta versión](https://github.com/jersonmontecino-lab/fix-master-cotizador/tree/1c7b7babc9ff452056e6ac63bfda6325dfb309fa). El informe conserva la huella local original.
