# Defensa del proyecto

Guion de la presentación: 7,5 minutos en cinco partes. Lo que se dice va en párrafos; la tabla de diapositivas del final y la lista de pasos son apoyo y no se leen. `python medir_guion.py` comprueba los tiempos, las cifras y que la demo coincida con `ensayo_demo.py`.

## 1. Problema y usuario (1 min)

Fix Master es una empresa ficticia de remodelaciones pequeñas en Santiago. El encargado arma cada presupuesto a mano: busca precios tienda por tienda, calcula envases, recargo e IVA en una planilla y escribe el documento para el cliente. Cada presupuesto le toma más de una hora, se olvida partidas que después se cobran como adicionales y a veces manda al cliente la versión con sus costos. El usuario es ese encargado, no el cliente final: necesita orientación con fuente, precios con respaldo, un cálculo sin errores y dos documentos separados, uno interno y uno comercial.

## 2. Solución y decisiones (1,5 min)

La solución son dos servicios en Docker compose. La API, hecha con FastAPI, responde preguntas citando el manual de la empresa, propone las partidas de una obra, busca precios en Chilemat, Sodimac, Easy y Construmart, calcula el presupuesto con Decimal y genera los dos PDF con reportlab. La interfaz es una mesa de trabajo: la IA arma las partidas, cada material se cotiza con un clic y la IA redacta la propuesta.

Tres decisiones explican el diseño. Primero, D-02: si el modelo real no responde, el servicio lo dice con un error 503 y no cambia de modelo en silencio. Segundo, D-05: un precio publicado no es una cotización, por eso cada precio guarda la tienda, el enlace y la hora, y el encargado lo confirma. Tercero, D-07: el PDF comercial nunca muestra costos y ninguno sale sin que el encargado marque la revisión. Sin clave, todo funciona con un modelo simulado, así cualquiera puede probarlo gratis.

## 3. Demostración en vivo (2 min)

Voy a recorrer siete pasos con la API y la interfaz abiertas. Si algo falla en vivo, muestro el respaldo en docs/demo_respaldo.md, que tiene las respuestas reales del último ensayo.

- PASO-1 Servicio vivo
- PASO-2 Una respuesta con su fuente
- PASO-3 Un presupuesto calculado
- PASO-4 Un error uniforme
- PASO-5 Un ataque rechazado
- PASO-6 Una limitación a la vista
- PASO-7 Una falla honesta sin modelo

Lo importante de la demo es que el sistema dice de dónde sale cada dato, se niega a lo que no corresponde con un error claro, y cuando le falta algo lo dice en vez de inventarlo.

## 4. Calidad y riesgos (2 min)

El proyecto tiene 135 pruebas automáticas con pytest, organizadas por componente, y ninguna usa la red ni la clave. Para comprobar que esas pruebas sirven, sembramos once defectos a propósito, como un redondeo bancario, un PDF comercial que muestra el precio unitario o un material que sale con el precio que escribió el modelo, y las pruebas detectaron los once. Cada prueba está trazada a un requerimiento de la ficha en la matriz de pruebas.

En seguridad probamos un catálogo de ataques: órdenes escondidas en la pregunta, en el manual y en el nombre de un producto, datos personales y claves. Todos se rechazan, salvo una orden parafraseada que el filtro no reconoce; eso está declarado como LIM-08 y la comprobación de citas evita que cambie la respuesta.

La matriz de riesgos tiene once riesgos. Los dos con mayor riesgo residual son R-01, presentar un precio publicado como si fuera una cotización, y R-09, olvidar partidas que después se cobran como adicionales. Ninguno se elimina con código: los dos quedan con supervisión humana, el encargado confirma cada precio y la visita técnica confirma el alcance. El verificador del Gate 3 junta todas estas comprobaciones en un solo puntaje.

## 5. Cierre y pendientes (1 min)

Queda pendiente, y lo digo claro. Primero, LIM-06: la instalación en frío se probó de forma automática y tardó menos de un minuto, pero todavía falta que otra persona siga el README sola. Segundo, LIM-07: el modelo real está configurado pero no se ejecutó, para no gastar créditos sin autorización. Tercero, LIM-03: los lectores de las tiendas dependen de páginas que cambian. El proyecto ya sirve para lo que promete: ordenar el presupuesto, mostrar de dónde sale cada número y no inventar ninguno. Gracias.

---

**Diapositivas**

| N | Diapositiva | Qué se ve |
|---|---|---|
| 1 | Problema y usuario | Una planilla de presupuesto hecha a mano y el encargado de Fix Master |
| 2 | Solución y decisiones | Los dos servicios, la mesa de trabajo en tres pestañas y las decisiones D-02 y D-05 |
| 3 | Demostración en vivo | La interfaz y la API en pantalla |
| 4 | Calidad y riesgos | Las cifras de las pruebas, la matriz de riesgos y el puntaje del Gate 3 |
| 5 | Cierre y pendientes | Lo que falta, con LIM-06 y LIM-07 |
