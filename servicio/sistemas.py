"""Sistemas constructivos que ofrece Fix Master por tipo de trabajo.

Cada trabajo (piso, pintura, tabique...) tiene uno o más sistemas. El sistema elegido cambia
las partidas y sus pasos (en servicio/recetas.py) y aporta a la propuesta sus ventajas, sus
consideraciones, las condiciones propias y lo que la garantía no cubre.

Los textos siguen el estilo de las cotizaciones de Fix Master: frases completas, en tercera
persona, sin precios ni marcas.
"""

TRABAJOS = {
    "pintura": {
        "nombre": "Pintura",
        "sistemas": {
            "interior": {
                "nombre": "Pintura interior esmalte al agua",
                "titulo": "Pintura interior",
                "ventajas": ["Terminación lavable y de bajo olor, apta para recintos habitados.",
                             "Secado rápido, lo que permite aplicar dos manos en la misma jornada."],
                "consideraciones": ["Las manchas de humedad activa reaparecen si no se corrige su origen.",
                                    "El color final se aprueba con una muestra antes de comprar."],
                "condiciones": ["La pintura se aplica sobre superficies secas, firmes y previamente preparadas."],
                "garantia": ["Desprendimientos o manchas provocados por humedad, filtraciones o condensación."],
            },
            "exterior": {
                "nombre": "Pintura exterior elastomérica",
                "titulo": "Pintura de fachada",
                "ventajas": ["Recubrimiento elástico que acompaña pequeños movimientos y puentea microfisuras.",
                             "Mayor resistencia a la lluvia y a la radiación solar que un látex interior."],
                "consideraciones": ["Requiere tiempo seco: la lluvia puede mover el plazo.",
                                    "Los trabajos en altura necesitan andamio o acceso seguro."],
                "condiciones": ["El plazo queda sujeto a las condiciones climáticas.",
                                "Se consideran las medidas de seguridad necesarias para trabajos en altura."],
                "garantia": ["Daños por filtraciones de cubierta, canales o elementos no intervenidos."],
            },
            "humedo": {
                "nombre": "Esmalte al agua antihongos para recintos húmedos",
                "titulo": "Pintura de recintos húmedos",
                "ventajas": ["Formulación antihongos para baños, cocinas y logias.",
                             "Terminación lavable que resiste la limpieza frecuente."],
                "consideraciones": ["Sin ventilación suficiente la condensación vuelve a manchar el cielo."],
                "condiciones": ["Se recomienda mantener ventilado el recinto durante el secado."],
                "garantia": ["Reaparición de hongos por condensación o falta de ventilación del recinto."],
            },
        },
    },
    "piso": {
        "nombre": "Piso",
        "sistemas": {
            "spc": {
                "nombre": "Piso vinílico SPC click",
                "titulo": "Suministro e instalación de piso vinílico SPC",
                "ventajas": ["Resistente al agua: sirve en cocinas y baños.",
                             "Instalación flotante y rápida, sin adhesivos ni tiempos de fraguado."],
                "consideraciones": ["Exige una base nivelada: las diferencias mayores a 3 mm en 2 m se corrigen antes.",
                                    "Un golpe fuerte con objetos punzantes puede marcar la superficie."],
                "condiciones": ["La instalación se realiza sobre una base seca, limpia y nivelada."],
                "garantia": ["Daños por humedad ascendente de la losa, golpes o arrastre de muebles sin protección."],
            },
            "flotante": {
                "nombre": "Piso flotante laminado",
                "titulo": "Suministro e instalación de piso flotante laminado",
                "ventajas": ["Buena relación entre costo y terminación tipo madera.",
                             "Instalación rápida sobre espuma niveladora."],
                "consideraciones": ["No se instala en zonas húmedas como baños o logias.",
                                    "El agua estancada hincha las uniones."],
                "condiciones": ["No se considera la instalación en recintos húmedos."],
                "garantia": ["Hinchamiento por derrames de agua, humedad o limpieza con exceso de agua."],
            },
            "porcelanato": {
                "nombre": "Porcelanato adherido",
                "titulo": "Suministro e instalación de porcelanato",
                "ventajas": ["Muy alta resistencia al desgaste y al agua; apto para alto tráfico.",
                             "Permite continuidad visual entre recintos secos y húmedos."],
                "consideraciones": ["Requiere demolición del piso existente y más días de obra.",
                                    "Los formatos grandes necesitan sistema de nivelación y una base regular."],
                "condiciones": ["El modelo, la tonalidad y el formato se aprueban antes de la compra.",
                                "El tiempo de ejecución es mayor que el de un sistema flotante."],
                "garantia": ["Piezas trizadas por golpes, movimientos estructurales o asentamientos de la losa."],
            },
        },
    },
    "ceramica": {
        "nombre": "Revestimiento cerámico",
        "sistemas": {
            "ceramica": {
                "nombre": "Cerámica adherida",
                "titulo": "Suministro e instalación de cerámica",
                "ventajas": ["Solución económica y fácil de reponer.",
                             "Amplia variedad de formatos y colores."],
                "consideraciones": ["Menor resistencia al impacto que el porcelanato."],
                "condiciones": ["El formato y el color se aprueban antes de la compra."],
                "garantia": ["Piezas trizadas por golpes o movimientos de la estructura."],
            },
            "porcelanato": {
                "nombre": "Porcelanato adherido",
                "titulo": "Suministro e instalación de porcelanato",
                "ventajas": ["Muy alta resistencia al desgaste y baja absorción de agua."],
                "consideraciones": ["Requiere adhesivo flexible y mayor tiempo de corte e instalación."],
                "condiciones": ["El formato y el color se aprueban antes de la compra."],
                "garantia": ["Piezas trizadas por golpes o movimientos de la estructura."],
            },
        },
    },
    "bano": {
        "nombre": "Baño",
        "sistemas": {
            "remodelacion": {
                "nombre": "Remodelación completa de baño",
                "titulo": "Remodelación de baño",
                "ventajas": ["Renueva cañerías, impermeabilización y terminaciones en una sola intervención."],
                "consideraciones": ["El baño queda fuera de uso durante la obra (8 a 12 días como referencia)."],
                "condiciones": ["Las cañerías ocultas en mal estado que aparezcan al demoler se informan antes de seguir.",
                                "Los artefactos y revestimientos se eligen y aprueban antes de comprar."],
                "garantia": ["Filtraciones de matrices, bajadas generales o redes del edificio no intervenidas."],
            },
            "adaptado": {
                "nombre": "Baño adaptado para movilidad reducida",
                "titulo": "Adaptación de baño para movilidad reducida",
                "ventajas": ["Ducha a nivel de piso sin desniveles y barras de apoyo firmes.",
                             "Mayor autonomía y seguridad para el usuario."],
                "consideraciones": ["Las barras necesitan muro sólido o refuerzo interior.",
                                    "La pendiente hacia el desagüe lineal puede exigir rebajar la losa."],
                "condiciones": ["Las alturas de barras y artefactos se definen con el usuario."],
                "garantia": ["Daños por uso de las barras distinto al apoyo previsto."],
            },
        },
    },
    "techumbre": {
        "nombre": "Techumbre",
        "sistemas": {
            "zinc": {
                "nombre": "Cubierta de planchas de zinc",
                "titulo": "Cambio de cubierta de techumbre",
                "ventajas": ["Cubierta liviana, durable y de rápida instalación."],
                "consideraciones": ["Las costaneras dañadas que aparezcan al desmontar se cotizan aparte."],
                "condiciones": ["El plazo queda sujeto a las condiciones climáticas.",
                                "Se consideran las medidas de seguridad necesarias para trabajos en altura."],
                "garantia": ["Daños por temporales extraordinarios, caída de ramas o intervención de terceros."],
            },
            "reparacion": {
                "nombre": "Reparación puntual de filtraciones",
                "titulo": "Reparación de filtraciones en techumbre",
                "ventajas": ["Solución rápida y de menor costo cuando la cubierta está en buen estado general."],
                "consideraciones": ["No reemplaza una cubierta envejecida: pueden aparecer nuevas filtraciones."],
                "condiciones": ["La reparación cubre solo los puntos identificados en la visita."],
                "garantia": ["Nuevas filtraciones en sectores de la cubierta no intervenidos."],
            },
        },
    },
    "impermeabilizacion": {
        "nombre": "Impermeabilización",
        "sistemas": {
            "liquida": {
                "nombre": "Membrana líquida con malla de refuerzo",
                "titulo": "Impermeabilización con membrana líquida",
                "ventajas": ["Capa continua sin uniones, que se adapta a encuentros y formas irregulares."],
                "consideraciones": ["Necesita tiempo seco y días de curado antes de recibir terminación."],
                "condiciones": ["Se realiza prueba de inundación antes de colocar la terminación."],
                "garantia": ["Daños por perforaciones posteriores, anclajes o intervención de terceros."],
            },
            "asfaltica": {
                "nombre": "Membrana asfáltica termofusionada",
                "titulo": "Impermeabilización con membrana asfáltica",
                "ventajas": ["Alta resistencia mecánica, apropiada para losas y terrazas transitables con protección."],
                "consideraciones": ["Requiere protección mecánica o pintura reflectante sobre la membrana."],
                "condiciones": ["Se realiza prueba de inundación antes de colocar la protección."],
                "garantia": ["Daños por perforaciones posteriores, anclajes o intervención de terceros."],
            },
        },
    },
    "electricidad": {
        "nombre": "Electricidad",
        "sistemas": {
            "superficial": {
                "nombre": "Canalización superficial",
                "titulo": "Adecuación de instalaciones eléctricas",
                "ventajas": ["No requiere picar muros: menos días y sin reparaciones posteriores."],
                "consideraciones": ["Las canalizaciones quedan a la vista."],
                "condiciones": ["La conexión se hace a la red existente, previa verificación de su capacidad."],
                "garantia": ["Fallas de la red eléctrica existente o del empalme, ajenas a los puntos instalados."],
            },
            "embutida": {
                "nombre": "Canalización embutida",
                "titulo": "Instalación eléctrica embutida",
                "ventajas": ["Terminación limpia, sin ductos a la vista."],
                "consideraciones": ["Requiere picar y reparar muros, con pintura posterior del sector."],
                "condiciones": ["Los circuitos nuevos los declara un instalador autorizado."],
                "garantia": ["Fallas de la red eléctrica existente o del empalme, ajenas a los puntos instalados."],
            },
        },
    },
    "gasfiteria": {
        "nombre": "Gasfitería",
        "sistemas": {
            "ppr": {
                "nombre": "Red de agua en PPR termofusionado",
                "titulo": "Trabajos de gasfitería",
                "ventajas": ["Uniones termofusionadas sin filtraciones por hilo y larga vida útil."],
                "consideraciones": ["Las obstrucciones en matrices o bajadas generales se evalúan aparte."],
                "condiciones": ["Se realiza prueba de presión o de funcionamiento al terminar."],
                "garantia": ["Obstrucciones o filtraciones en redes del edificio no intervenidas."],
            },
        },
    },
    "tabique": {
        "nombre": "Tabique",
        "sistemas": {
            "volcanita": {
                "nombre": "Tabique de estructura metálica y volcanita",
                "titulo": "Construcción de tabique de volcanita",
                "ventajas": ["Construcción seca, rápida y liviana.",
                             "Permite pasar instalaciones e incorporar aislación."],
                "consideraciones": ["Para colgar muebles pesados se dejan refuerzos interiores."],
                "condiciones": ["En recintos húmedos se usa placa resistente a la humedad (RH)."],
                "garantia": ["Fisuras en juntas por movimientos de la estructura del inmueble."],
            },
            "ladrillo": {
                "nombre": "Albañilería de ladrillo fiscal",
                "titulo": "Construcción de muro de albañilería",
                "ventajas": ["Muro sólido, con buena resistencia al fuego y aislación acústica."],
                "consideraciones": ["Más días por tiempos de fraguado y mayor peso sobre la losa."],
                "condiciones": ["Se valida previamente que la estructura existente admite el muro."],
                "garantia": ["Fisuras por asentamientos o movimientos estructurales del inmueble."],
            },
        },
    },
    "mueble": {
        "nombre": "Mueble a medida",
        "sistemas": {
            "melamina": {
                "nombre": "Mueble de melamina de 18 mm",
                "titulo": "Fabricación e instalación de mobiliario a medida",
                "ventajas": ["Fabricación a medida, con buena relación entre costo y durabilidad."],
                "consideraciones": ["La melamina se daña con agua estancada en los cantos."],
                "condiciones": ["El diseño y el color se aprueban antes de fabricar."],
                "garantia": ["Daños por humedad, sobrecarga o mal uso de puertas y cajones."],
            },
        },
    },
}


def sistema(trabajo, clave):
    """El sistema pedido o, si no existe, el primero del trabajo."""
    opciones = TRABAJOS[trabajo]["sistemas"]
    return clave if clave in opciones else next(iter(opciones))


def datos(trabajo, clave):
    return TRABAJOS[trabajo]["sistemas"][sistema(trabajo, clave)]


def opciones(trabajo):
    return [{"clave": c, "nombre": s["nombre"]} for c, s in TRABAJOS[trabajo]["sistemas"].items()]
