# Transferencia

Registro de la prueba de traspaso: si alguien sin contexto puede instalar, probar y usar el proyecto con solo el README.

## Meta

De la copia del repositorio a la primera consulta respondida en menos de 15 min, sin preguntarle nada al autor y sin clave de API.

## Quién y cómo

Lo recorrió `probar_en_frio.py`: copia limpia en una carpeta temporal, entorno virtual nuevo, los comandos del README tal como están escritos, las pruebas, el arranque y una consulta. Después, el autor leyó el README como si fuera nuevo y anotó cada duda. No lo recorrió otra persona: eso queda pendiente (LIM-06).

## Recorrido

| Paso | Comando del README | Resultado |
|---|---|---|
| Copia | `git clone` | Sin `.env` ni archivos de caché |
| Instalación | `pip install -r requirements-dev.txt` | 38 s con la caché de pip |
| Pruebas | `python -m pytest -q` | Todas pasan, sin red |
| Arranque | `python -m uvicorn servicio.main:app` | `/salud` en 1,1 s |
| Consulta | `POST /consultas` | Responde y cita `condiciones.txt` |

Tiempo medido: 0,8 min, de la copia a la primera consulta.

## Preguntas

| ID | Pregunta que surgió | Respuesta en el proyecto |
|---|---|---|
| P-01 | ¿Necesito una clave para probarlo? | No: `MODELO=simulado` es el valor por defecto y la guía responde con el manual (D-04). |
| P-02 | ¿Las pruebas llaman a las tiendas o al modelo? | No: corren con el modelo y las tiendas simulados y con páginas guardadas (README, sección Pruebas). |
| P-03 | ¿Qué hago si el puerto 8000 ya está ocupado? | `python iniciar.py --api 8023 --interfaz 8024`, o `PUERTO_API` y `PUERTO_INTERFAZ` en Docker. |
| P-04 | ¿Por qué se omite una prueba de la interfaz? | Necesita Node con `jsdom`; sin Node se omite y el resto corre igual (README, Requisitos). |
| P-05 | ¿El precio que muestra el buscador es una cotización? | No: es el precio publicado a esa hora, con enlace y respaldo; se revisa antes de presentar (D-05, LIM-03). |

## Arreglos

| ID | Qué faltaba | Dónde se arregló | Estado |
|---|---|---|---|
| AR-01 | El README no decía que Node es opcional | `README.md`, sección Requisitos | Aplicado |
| AR-02 | No había forma de cambiar los puertos sin Docker | `iniciar.py`, opciones `--api` y `--interfaz` | Aplicado |
| AR-03 | El ensayo de la demo fallaba si otro proyecto usaba el puerto 8000 | `ensayo_demo.py`, variable `DEMO_PUERTO_BASE` | Aplicado |
| AR-04 | Los comandos solo servían en Windows | `README.md`, equivalentes para Linux y macOS | Aplicado |
| AR-05 | No estaban documentados los puertos de Docker | `.env.example`, `PUERTO_API` y `PUERTO_INTERFAZ` | Aplicado |

## Producto

Quien continúa recibe el repositorio con su `README.md`, la carpeta `docs/` (ficha, decisiones, limitaciones, API, matrices, registro y defensa), los verificadores en la raíz y la composición de Docker. Con eso puede instalar, probar, levantar los dos servicios y presentar la demo sin el autor.

## Pendiente

- Que otra persona siga el README sola y cronometre su recorrido (LIM-06).
- Repetir este registro cada vez que cambie el README: la huella de abajo deja de coincidir.

Huella del README: bd919ca2db4c
