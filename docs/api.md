# API de Fix Master Cotizador

Documento generado por `python generar_api_md.py` a partir del contrato de la API. Los ejemplos usan el modelo y las tiendas simulados.

Todas las respuestas llevan la cabecera `X-Consulta`. Todo error responde con la misma forma: `{"codigo": "...", "mensaje": "..."}`.

| Código | Estado | Cuándo |
|---|---|---|
| entrada_invalida | 422 | Un campo falta, sobra, es inválido o el cuerpo no es JSON |
| datos_personales | 422 | El texto trae correo, teléfono, RUT, dirección, enlace o clave |
| entrada_rechazada | 422 | El término de búsqueda trae una orden |
| falta_revision | 409 | Se pide un PDF sin marcar la revisión |
| falta_cliente | 422 | Se pide el PDF comercial sin el nombre del cliente |
| no_encontrado | 404 | La ruta no existe |
| metodo_no_permitido | 405 | La ruta existe con otro método |
| modelo_no_disponible | 503 | Modo real sin clave o el proveedor no respondió |

## GET /salud

Estado del servicio y modo del modelo y de los precios.

Respuesta 200:

```json
{
  "estado": "ok",
  "version": "4.0",
  "modelo_activo": "simulado",
  "precios": "simulado"
}
```

## POST /consultas

Responde una duda con el manual de Fix Master y cita la fuente.

`Pregunta`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| pregunta | string | sí | mín. 1 car., máx. 500 car. |

Petición:

```json
{
  "pregunta": "¿Cómo se paga el trabajo?"
}
```

Respuesta 200:

```json
{
  "respuesta": "La forma de pago de Fix Master es un abono de 50 % al aceptar el presupuesto y el 50 % restante al término de los trabajos, salvo otro acuerdo con el cliente. [condiciones.txt]",
  "fuentes": [
    {
      "archivo": "condiciones.txt",
      "titulo": "Condiciones comerciales"
    }
  ],
  "modo": "simulado",
  "version": "guia_v1"
}
```

Petición:

```json
{
  "pregunta": ""
}
```

Respuesta 422:

```json
{
  "codigo": "entrada_invalida",
  "mensaje": "Revisa estos campos: pregunta."
}
```

## POST /desglose

Propone partidas (sin precio) y preguntas pendientes para una solicitud.

`Solicitud`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| descripcion | string | sí | mín. 3 car., máx. 500 car. |

Petición:

```json
{
  "descripcion": "Pintar living con fisuras"
}
```

Respuesta 200:

```json
{
  "partidas": [
    {
      "nombre": "Preparación de muros",
      "unidad": "m²",
      "tipo": "confirmado"
    },
    {
      "nombre": "Pintura de muros",
      "unidad": "m²",
      "tipo": "confirmado"
    },
    {
      "nombre": "Reparación de fisuras",
      "unidad": "ml",
      "tipo": "opcional"
    }
  ],
  "preguntas": [
    "¿En qué estado está el muro?",
    "¿Hay humedad o salitre?",
    "¿Qué terminación y cuántas manos?",
    "¿Cuál es el rendimiento del fabricante?",
    "¿Cómo es el acceso a la altura de trabajo?"
  ],
  "modo": "simulado"
}
```

## GET /empresa

Datos de la empresa para prellenar la cotización (sin datos bancarios).

## POST /armado

Arma partidas con materiales, mano de obra, extras, preguntas y supuestos (materiales sin precio).

`Trabajo`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| descripcion | string | sí | mín. 3 car., máx. 500 car. |
| superficie | number o null | no |  |
| sistemas | object | no |  |

## POST /calculo

Cuánto material necesita una labor (cantidades con rendimiento y merma declarados), sin precios.

`Trabajo`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| descripcion | string | sí | mín. 3 car., máx. 500 car. |
| superficie | number o null | no |  |
| sistemas | object | no |  |

## POST /redaccion

Redacta la propuesta comercial por partidas: alcance, materiales, plazo, exclusiones y observaciones.

`Encargo`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| titulo | string | sí | mín. 3 car., máx. 64 car., patrón `^[^\x00-\x1f<>]+$` |
| comuna | string | no | máx. 48 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| plazo | integer | no | ≥ 1.0, ≤ 365.0, por defecto 1 |
| neto | integer | no | ≥ 0.0, ≤ 10000000000.0, por defecto 0 |
| superficie | number o null | no |  |
| informe | boolean | no | por defecto False |
| notas | string | no | máx. 1200 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$`, por defecto  |
| partidas | lista de PartidaRedaccion | sí | máx. 12 elementos |

`PartidaRedaccion`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| nombre | string | sí | mín. 1 car., máx. 54 car., patrón `^[^\x00-\x1f<>]+$` |
| descripcion | string | no | máx. 700 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| pasos | lista de string | no | máx. 10 elementos |
| trabajo | string | no | máx. 30 car., patrón `^[a-z]*$`, por defecto  |
| sistema | string | no | máx. 20 car., patrón `^[a-z]*$`, por defecto  |
| items | lista de ItemRedaccion | no | máx. 40 elementos |

`ItemRedaccion`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| tipo | string | no | máx. 20 car., por defecto material |
| nombre | string | sí | mín. 1 car., máx. 54 car., patrón `^[^\x00-\x1f<>]+$` |
| cantidad | number o null | no |  |
| unidad | string | no | máx. 10 car., por defecto  |

## POST /precios

Busca un material en Chilemat, Sodimac, Easy y Construmart.

`Material`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| material | string | sí | mín. 2 car., máx. 70 car. |

Petición:

```json
{
  "material": "pintura latex blanco"
}
```

Respuesta 200:

```json
{
  "termino": "pintura latex blanco",
  "modo": "simulado",
  "consultado": "AAAA-MM-DDThh:mm:ss",
  "tiendas": [
    {
      "tienda": "Chilemat",
      "estado": "ok",
      "resultados": [
        {
          "nombre": "Pintura látex blanco 1 galón (ejemplo ficticio)",
          "precio": 15990,
          "sku": "EJ-0",
          "enlace": "https://www.chilemat.com/pintura%20latex%20blanco?_q=pintura%20latex%20blanco&map=ft",
          "coincidencia": 1.0,
          "contenido": 3.785,
          "unidad": "litro",
          "por_unidad": 4225
        }
      ],
      "enlace_busqueda": "https://www.chilemat.com/pintura%20latex%20blanco?_q=pintura%20latex%20blanco&map=ft",
      "mensaje": "Datos de ejemplo: no son precios reales."
    },
    {
      "tienda": "Sodimac",
      "estado": "ok",
      "resultados": [
        {
          "nombre": "Pintura látex blanco 4 litros (ejemplo ficticio)",
          "precio": 19040,
          "sku": "EJ-1",
          "enlace": "https://www.sodimac.cl/sodimac-cl/search?Ntt=pintura%20latex%20blanco",
          "coincidencia": 1.0,
          "contenido": 4.0,
          "unidad": "litro",
          "por_unidad": 4760
        }
      ],
      "enlace_busqueda": "https://www.sodimac.cl/sodimac-cl/search?Ntt=pintura%20latex%20blanco",
      "mensaje": "Datos de ejemplo: no son precios reales."
    }
  ]
}
```

## POST /compras

Envases completos y costo efectivo con despacho para una necesidad.

`Compra`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| necesito | number o string | sí |  |
| contenido | number o string | sí |  |
| precio_envase | integer | sí | ≥ 1.0, ≤ 100000000.0 |
| despacho | integer | no | ≥ 0.0, ≤ 10000000.0, por defecto 0 |

Petición:

```json
{
  "necesito": "26",
  "contenido": "3.785",
  "precio_envase": 5034,
  "despacho": 5000
}
```

Respuesta 200:

```json
{
  "envases": 7,
  "compra": 35238,
  "despacho": 5000,
  "total": 40238
}
```

## POST /presupuestos

Calcula importes, costo, recargo, neto, IVA, total y margen.

`Obra`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| cliente | Cliente | no |  |
| codigo | string | no | máx. 16 car., patrón `^(?:[A-Z]{2,3}-\d{4}-\d{1,5})?$`, por defecto  |
| titulo | string | sí | mín. 3 car., máx. 64 car., patrón `^[^\x00-\x1f<>]+$` |
| partidas | lista de Partida | sí | máx. 60 elementos |
| recargo | number o string | sí |  |
| iva | number o string | sí |  |
| plazo | integer | sí | ≥ 1.0, ≤ 365.0 |
| condiciones | string | sí | mín. 3 car., máx. 400 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]+$` |
| revisado | boolean | no | por defecto False |
| maestro | string | no | máx. 40 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| ayudantes | string | no | máx. 40 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| propuesta | Propuesta o null | no |  |

`Cliente`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| nombre | string | no | máx. 70 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| comuna | string | no | máx. 48 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |

`Partida`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| nombre | string | sí | mín. 1 car., máx. 54 car., patrón `^[^\x00-\x1f<>]+$` |
| cantidad | number o string | sí |  |
| unidad | día | m² | ml | unidad | global | m³ | kg | litro | rollo | tineta | saco | plancha | caja | viaje | punto | sí |  |
| precio | integer | sí | ≥ 1.0, ≤ 100000000.0 |
| tipo | mano de obra | material | equipo | gasto | transporte | retiro | traslado | otro | no | por defecto otro |
| grupo | string | no | máx. 54 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| fuente | string | no | máx. 200 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |

`Propuesta`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| informe | Informe o null | no |  |
| alcance | lista de Alcance | no | máx. 12 elementos |
| condiciones | lista de string | no | máx. 12 elementos |
| plazo | string | no | máx. 400 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$`, por defecto  |
| garantia | string | no | máx. 400 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$`, por defecto  |
| exclusiones_garantia | lista de string | no | máx. 8 elementos |
| pago | lista de Etapa | no | máx. 4 elementos |
| vigencia | string | no | máx. 120 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$`, por defecto  |
| valor_por_partida | boolean | no | por defecto False |

`Informe`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| texto | lista de string | sí | máx. 5 elementos |
| conclusion | string | no | máx. 900 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$`, por defecto  |

`Alcance`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| partida | string | sí | mín. 1 car., máx. 54 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$` |
| pasos | lista de string | sí | máx. 10 elementos |

`Etapa`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| etapa | string | sí | mín. 1 car., máx. 30 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$` |
| porcentaje | integer | sí | ≥ 1.0, ≤ 100.0 |
| momento | string | sí | mín. 1 car., máx. 160 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$` |

Petición:

```json
{
  "cliente": {
    "nombre": "Cliente de ejemplo",
    "comuna": "Ñuñoa"
  },
  "titulo": "Pintura interior 90 m²",
  "partidas": [
    {
      "nombre": "Maestro pintor",
      "cantidad": "10",
      "unidad": "día",
      "precio": 60000,
      "tipo": "mano de obra"
    },
    {
      "nombre": "Ayudante",
      "cantidad": "10",
      "unidad": "día",
      "precio": 30000,
      "tipo": "mano de obra"
    },
    {
      "nombre": "Insumos",
      "cantidad": "1",
      "unidad": "global",
      "precio": 230000,
      "tipo": "material",
      "fuente": "Proveedor de ejemplo · ejemplo ficticio"
    }
  ],
  "recargo": "20",
  "iva": "19",
  "plazo": 5,
  "condiciones": "Pago propuesto: 50 % al inicio y 50 % al término.",
  "revisado": true
}
```

Respuesta 200:

```json
{
  "importes": [
    600000,
    300000,
    230000
  ],
  "costo": 1130000,
  "recargo": 226000,
  "neto": 1356000,
  "impuesto": 257640,
  "total": 1613640,
  "margen": 16.67,
  "abono": 806820
}
```

## POST /presupuestos/pdf

PDF interno (con costos y respaldo) o comercial (solo alcance y totales de venta).

Parámetro `tipo` (query): interno | comercial.

`Obra`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| cliente | Cliente | no |  |
| codigo | string | no | máx. 16 car., patrón `^(?:[A-Z]{2,3}-\d{4}-\d{1,5})?$`, por defecto  |
| titulo | string | sí | mín. 3 car., máx. 64 car., patrón `^[^\x00-\x1f<>]+$` |
| partidas | lista de Partida | sí | máx. 60 elementos |
| recargo | number o string | sí |  |
| iva | number o string | sí |  |
| plazo | integer | sí | ≥ 1.0, ≤ 365.0 |
| condiciones | string | sí | mín. 3 car., máx. 400 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]+$` |
| revisado | boolean | no | por defecto False |
| maestro | string | no | máx. 40 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| ayudantes | string | no | máx. 40 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| propuesta | Propuesta o null | no |  |

`Cliente`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| nombre | string | no | máx. 70 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| comuna | string | no | máx. 48 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |

`Partida`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| nombre | string | sí | mín. 1 car., máx. 54 car., patrón `^[^\x00-\x1f<>]+$` |
| cantidad | number o string | sí |  |
| unidad | día | m² | ml | unidad | global | m³ | kg | litro | rollo | tineta | saco | plancha | caja | viaje | punto | sí |  |
| precio | integer | sí | ≥ 1.0, ≤ 100000000.0 |
| tipo | mano de obra | material | equipo | gasto | transporte | retiro | traslado | otro | no | por defecto otro |
| grupo | string | no | máx. 54 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |
| fuente | string | no | máx. 200 car., patrón `^[^\x00-\x1f<>]*$`, por defecto  |

`Propuesta`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| informe | Informe o null | no |  |
| alcance | lista de Alcance | no | máx. 12 elementos |
| condiciones | lista de string | no | máx. 12 elementos |
| plazo | string | no | máx. 400 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$`, por defecto  |
| garantia | string | no | máx. 400 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$`, por defecto  |
| exclusiones_garantia | lista de string | no | máx. 8 elementos |
| pago | lista de Etapa | no | máx. 4 elementos |
| vigencia | string | no | máx. 120 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$`, por defecto  |
| valor_por_partida | boolean | no | por defecto False |

`Informe`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| texto | lista de string | sí | máx. 5 elementos |
| conclusion | string | no | máx. 900 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$`, por defecto  |

`Alcance`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| partida | string | sí | mín. 1 car., máx. 54 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$` |
| pasos | lista de string | sí | máx. 10 elementos |

`Etapa`:

| Campo | Tipo | Obligatorio | Límites |
|---|---|---|---|
| etapa | string | sí | mín. 1 car., máx. 30 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$` |
| porcentaje | integer | sí | ≥ 1.0, ≤ 100.0 |
| momento | string | sí | mín. 1 car., máx. 160 car., patrón `^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$` |

Petición:

```json
{
  "cliente": {
    "nombre": "Cliente de ejemplo",
    "comuna": "Ñuñoa"
  },
  "titulo": "Pintura interior 90 m²",
  "partidas": [
    {
      "nombre": "Maestro pintor",
      "cantidad": "10",
      "unidad": "día",
      "precio": 60000,
      "tipo": "mano de obra"
    },
    {
      "nombre": "Ayudante",
      "cantidad": "10",
      "unidad": "día",
      "precio": 30000,
      "tipo": "mano de obra"
    },
    {
      "nombre": "Insumos",
      "cantidad": "1",
      "unidad": "global",
      "precio": 230000,
      "tipo": "material",
      "fuente": "Proveedor de ejemplo · ejemplo ficticio"
    }
  ],
  "recargo": "20",
  "iva": "19",
  "plazo": 5,
  "condiciones": "Pago propuesto: 50 % al inicio y 50 % al término.",
  "revisado": false
}
```

Respuesta 409:

```json
{
  "codigo": "falta_revision",
  "mensaje": "Confirma la revisión de las partidas antes de exportar."
}
```
