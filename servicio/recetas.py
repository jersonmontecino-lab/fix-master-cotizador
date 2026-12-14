"""Partidas tipo de Fix Master: el armado y la redacción del modo simulado.

Cada receta reúne lo que un maestro de Fix Master considera para un tipo de trabajo:
las partidas en orden de ejecución, el proceso que se explica al cliente, los materiales
con su término de búsqueda y la cantidad calculada con un rendimiento de referencia,
la mano de obra en días y las preguntas para la visita.

Reglas que se respetan siempre:
- Ningún material lleva precio: el precio sale de una tienda y lo confirma el encargado.
- Solo llevan precio las tarifas propias de Fix Master (maestro, ayudante y gasto menor),
  que vienen del manual (condiciones.txt) y se pueden cambiar en la pantalla.
- Cada cantidad calculada con un rendimiento de referencia se declara como supuesto.
"""
import math
import re

from servicio import sistemas
from servicio.seguridad import normal
from servicio.sistemas import TRABAJOS

TARIFAS = {"maestro": 60000, "ayudante": 30000, "gasto menor": 15000}
MERMA = 0.10


def superficie(texto):
    """m² escritos en la descripción: «90 m²», «90 m2», «90 metros cuadrados»."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:m²|m2|mt2|mts2|mts²|metros? cuadrados?)", texto, re.I)
    return float(m.group(1).replace(",", ".")) if m else None


def numero(texto, palabras):
    """Un número escrito antes de una palabra: «6 enchufes» -> 6."""
    m = re.search(r"(\d+)\s*(?:" + palabras + r")", normal(texto))
    return int(m.group(1)) if m else None


def arriba(valor, decimales=0):
    factor = 10 ** decimales
    return math.ceil(valor * factor - 1e-9) / factor


def material(nombre, buscar, cantidad, unidad, nota=""):
    return {"tipo": "material", "nombre": nombre, "buscar": buscar,
            "cantidad": cantidad, "unidad": unidad, "precio": None, "nota": nota}


def obra_de_mano(rol, dias, nota=""):
    nombre = "Maestro" if rol == "maestro" else "Ayudante"
    return {"tipo": "mano de obra", "nombre": nombre, "rol": rol, "buscar": None,
            "cantidad": dias, "unidad": "día", "precio": TARIFAS[rol], "nota": nota}


def equipo(nombre, buscar, cantidad=1, unidad="unidad"):
    return {"tipo": "material", "nombre": nombre, "buscar": buscar, "cantidad": cantidad,
            "unidad": unidad, "precio": None, "nota": "Herramienta o insumo de la partida"}


def dias(m2, por_dia, minimo=1):
    return max(minimo, arriba((m2 or 0) / por_dia)) if m2 else minimo


# ------------------------------------------------------------------ recetas

def recortar(nombre, corto):
    """Los nombres de partida caben en 54 caracteres: si no, se usa la forma corta."""
    return nombre if len(nombre) <= 54 else corto[:54]


def partida(nombre, pasos, items, tipo="confirmado", trabajo="", clave=""):
    """Una partida con sus pasos (lo que verá el cliente) y sus ítems (lo que se cotiza)."""
    return {"nombre": nombre, "tipo": tipo, "pasos": pasos, "descripcion": " ".join(pasos[:3]),
            "items": items, "trabajo": trabajo, "sistema": clave}


PROTECCION = ["Protección de pisos, muebles y elementos que no forman parte de los trabajos.",
              "Organización del área de trabajo y acopio de materiales."]
LIMPIEZA = ["Retiro de residuos y materiales excedentes generados durante la ejecución.",
            "Limpieza general de los sectores intervenidos.",
            "Revisión final y entrega de los trabajos ejecutados."]


def pintura(t, m2, clave):
    m2 = m2 or 0
    sup = []
    litros = arriba(m2 * 2 / 10) if m2 else None
    sellador = arriba(m2 / 10) if m2 else None
    if m2:
        sup.append(f"Pintura: 2 manos a 10 m² por litro y por mano (referencia del manual): {litros:g} L para {m2:g} m².")
        sup.append(f"Mano de obra: 35 m² por día de maestro con ayudante: {dias(m2, 35)} días.")
    producto = {"interior": ("Pintura esmalte al agua", "esmalte al agua"),
                "exterior": ("Pintura elastomérica exterior", "pintura elastomerica"),
                "humedo": ("Esmalte al agua antihongos", "esmalte antihongos")}[clave]
    superficie_txt = f", correspondiente a una superficie aproximada de {m2:g} m²" if m2 else ""
    partidas = [
        partida("Protección y preparación de superficies", PROTECCION + [
            f"Raspado y retiro de pintura suelta o material deteriorado{superficie_txt}.",
            "Aplicación localizada de pasta muro para corregir imperfecciones superficiales.",
            "Lijado, limpieza y preparación general para recibir el nuevo recubrimiento."],
            [material("Cubrepiso", "polietileno rollo", max(1, arriba(m2 / 25)) if m2 else 1, "rollo"),
             material("Cinta de enmascarar", "cinta enmascarar", max(2, arriba(m2 / 30)) if m2 else 2, "rollo"),
             material("Lija para muro", "lija pared", 6, "unidad"),
             material("Pasta muro", "pasta muro", max(1, arriba(m2 / 60)) if m2 else 1, "tineta",
                      "Reparación de imperfecciones menores")], trabajo="pintura", clave=clave),
        partida(recortar(f"Suministro y aplicación de {producto[0].lower()}", f"Aplicación de {producto[0].lower()}"), [
            "Aplicación de sellador o imprimante en las superficies reparadas.",
            f"Suministro de {producto[0].lower()}, o equivalente técnico aprobado.",
            "Aplicación de dos manos de pintura, respetando los tiempos de secado indicados por el fabricante.",
            "Ejecución de cortes y encuentros en marcos, esquinas y elementos existentes.",
            "Retoques y correcciones para obtener una terminación uniforme de textura y color."],
            [material("Sellador para muro", "sellador muro", sellador, "litro",
                      "1 mano a 10 m² por litro; confirmar con la ficha del producto"),
             material(producto[0], producto[1], litros, "litro",
                      "2 manos a 10 m² por litro; confirmar con la ficha del producto"),
             equipo("Rodillo y bandeja", "rodillo pintura", 2),
             equipo("Brocha", "brocha", 2),
             obra_de_mano("maestro", dias(m2, 35), "Referencia: 35 m² por día"),
             obra_de_mano("ayudante", dias(m2, 35))], trabajo="pintura", clave=clave),
    ]
    if re.search(r"fisur|griet|trizad", t):
        partidas.insert(1, partida("Reparación de fisuras", [
            "Apertura de fisuras en V para asegurar la adherencia del relleno.",
            "Limpieza y retiro de material suelto.",
            "Relleno con sellador elastomérico o pasta muro según el tipo de fisura.",
            "Lijado y nivelación con la superficie existente."],
            [material("Sellador elastomérico", "sellador fisuras", None, "unidad",
                      "Cantidad según los metros de fisura medidos en la visita"),
             obra_de_mano("maestro", 1, "Ajustar según los metros de fisura")],
            tipo="opcional", trabajo="pintura", clave=clave))
    preguntas = ["¿En qué estado está el muro y hay humedad o salitre?",
                 "¿Qué terminación quiere el cliente (mate, satinado o semibrillo) y de qué color?",
                 "¿Cuál es el rendimiento que indica el fabricante de la pintura elegida?",
                 "¿Cómo es el acceso y la altura de los muros?"]
    if not m2:
        preguntas.insert(0, "¿Cuántos m² hay que pintar?")
    return partidas, preguntas, sup


def revestimiento(t, m2, clave, trabajo):
    """Cerámica o porcelanato adherido, en piso o muro."""
    porcelanato = clave == "porcelanato"
    nombre = "porcelanato" if porcelanato else "cerámica"
    sup = []
    palmeta = arriba(m2 * (1.15 if porcelanato else 1 + MERMA), 1) if m2 else None
    adhesivo = arriba(m2 * 4.5) if m2 else None
    if m2:
        merma = "15 %" if porcelanato else "10 %"
        sup.append(f"Revestimiento: {m2:g} m² más {merma} de merma = {palmeta:g} m² (se compran cajas completas).")
        sup.append(f"Adhesivo: 4,5 kg por m² con llana dentada: {adhesivo:g} kg.")
    superficie_txt = f" en una superficie aproximada de {m2:g} m²" if m2 else ""
    partidas = []
    if re.search(r"retir|cambi|sacar|demol|renov", t):
        partidas.append(partida("Retiro de revestimiento existente", PROTECCION + [
            f"Demolición y retiro controlado del revestimiento existente{superficie_txt}.",
            "Eliminación de restos de adhesivo que interfieran con la nueva instalación.",
            "Recolección y acopio de los residuos de la demolición."],
            [obra_de_mano("maestro", max(1, dias(m2, 20))), obra_de_mano("ayudante", max(1, dias(m2, 20)))],
            trabajo=trabajo, clave=clave))
    partidas.append(partida(f"Suministro e instalación de {nombre}", [
        "Revisión y preparación de la base; corrección de imperfecciones menores.",
        f"Suministro de {nombre}{superficie_txt}, considerando material adicional para cortes y remanente.",
        "Distribución y modulación previa de las piezas.",
        f"Instalación mediante adhesivo {'flexible apto para porcelanato' if porcelanato else 'cerámico'}"
        + (" y sistema de nivelación." if porcelanato else "."),
        "Cortes perimetrales y en encuentros con marcos, puertas e instalaciones existentes.",
        "Fraguado de juntas y limpieza posterior del revestimiento."],
        [material(nombre.capitalize(), "porcelanato" if porcelanato else "ceramica piso", palmeta, "m²",
                  "Incluye merma por cortes y selección de piezas"),
         material("Adhesivo" + (" flexible para porcelanato" if porcelanato else " cerámico"),
                  "adhesivo porcelanato" if porcelanato else "adhesivo ceramico", adhesivo, "kg",
                  "4,5 kg por m²; confirmar en el saco"),
         material("Fragüe", "frague", max(1, arriba(m2 * 0.5)) if m2 else None, "kg"),
         equipo("Sistema de nivelación" if porcelanato else "Crucetas",
                "niveladores porcelanato" if porcelanato else "crucetas ceramica", 2, "unidad"),
         obra_de_mano("maestro", dias(m2, 8 if porcelanato else 10), f"Referencia: {8 if porcelanato else 10} m² por día"),
         obra_de_mano("ayudante", dias(m2, 8 if porcelanato else 10))], trabajo=trabajo, clave=clave))
    if trabajo == "piso" or re.search(r"\bpiso", t):
        partidas.append(partida("Guardapolvos de terminación", [
            "Suministro de guardapolvos del mismo revestimiento o compatibles.",
            "Corte de piezas y ejecución de encuentros interiores y exteriores.",
            "Instalación con adhesivo, fragüe y sellado de encuentros."],
            [material("Guardapolvo", "guardapolvo porcelanato" if porcelanato else "guardapolvo ceramica",
                      arriba(4 * math.sqrt(m2)) if m2 else None, "ml", "Perímetro estimado; medir en la visita")],
            trabajo=trabajo, clave=clave))
    preguntas = ["¿Qué formato y modelo eligió el cliente?", "¿Es piso, muro o ambos?",
                 "¿En qué estado está la base y hay que retirar el revestimiento anterior?"]
    if not m2:
        preguntas.insert(0, "¿Cuántos m² hay que revestir?")
    return partidas, preguntas, sup


def ceramica(t, m2, clave):
    return revestimiento(t, m2, clave, "ceramica")


def piso(t, m2, clave):
    if clave == "porcelanato":
        return revestimiento(t, m2, clave, "piso")
    flotante = clave == "flotante"
    nombre = "piso flotante laminado" if flotante else "piso vinílico SPC"
    sup = []
    total = arriba(m2 * (1 + MERMA), 1) if m2 else None
    perimetro = arriba(4 * math.sqrt(m2)) if m2 else None
    if m2:
        sup.append(f"Piso: {m2:g} m² más 10 % de merma = {total:g} m² en cajas completas.")
        sup.append(f"Junquillo: perímetro estimado de un recinto cuadrado, {perimetro:g} ml; medir en la visita.")
    superficie_txt = f" en una superficie aproximada de {m2:g} m²" if m2 else ""
    items = [material("Piso flotante" if flotante else "Piso vinílico SPC",
                      "piso flotante" if flotante else "piso vinilico spc", total, "m²", "Incluye 10 % de merma")]
    if flotante:
        items.append(material("Espuma niveladora", "espuma piso flotante", arriba(m2 * 1.05) if m2 else None, "m²"))
    items += [obra_de_mano("maestro", dias(m2, 30), "Referencia: 30 m² por día"),
              obra_de_mano("ayudante", dias(m2, 30))]
    partidas = []
    if re.search(r"retir|sacar|cambi|renov", t):
        partidas.append(partida("Retiro y desmontaje de piso existente", PROTECCION + [
            f"Desmontaje y retiro del piso existente{superficie_txt}.",
            "Retiro de junquillos, guardapolvos y elementos de terminación.",
            "Limpieza y despeje de la superficie para evaluar el pavimento base."],
            [obra_de_mano("ayudante", max(1, dias(m2, 40)))], trabajo="piso", clave=clave))
    partidas.append(partida(f"Suministro e instalación de {nombre}", [
        "Revisión de niveles y condiciones de la base antes de instalar.",
        f"Suministro de {nombre}{superficie_txt}, considerando material adicional para cortes y ajustes.",
        "Instalación flotante" + (" sobre espuma niveladora" if flotante else " con sistema click") + ".",
        "Cortes y ajustes en encuentros con marcos, muros y accesos.",
        "Separaciones de dilatación perimetrales según las recomendaciones del fabricante.",
        "Revisión de uniones, alineación y limpieza del piso instalado."], items, trabajo="piso", clave=clave))
    partidas.append(partida("Suministro e instalación de junquillos", [
        "Suministro de junquillos para los encuentros entre el piso y los muros.",
        "Dimensionado, corte y ejecución de esquinas.",
        "Instalación con adhesivo o fijaciones compatibles y revisión de terminaciones."],
        [material("Junquillo", "junquillo", perimetro, "ml", "Perímetro estimado; confirmar en la visita")],
        trabajo="piso", clave=clave))
    partidas.append(partida("Nivelación de pavimento base", [
        "Identificación de desniveles mayores a 3 mm en 2 m.",
        "Aplicación de autonivelante en los sectores que lo requieran.",
        "Verificación de la superficie antes de instalar."],
        [material("Autonivelante", "autonivelante", None, "saco", "Cantidad según la superficie a nivelar")],
        tipo="opcional", trabajo="piso", clave=clave))
    preguntas = ["¿Hay que retirar el piso existente?", "¿Está la base seca y nivelada?",
                 "¿Qué modelo y color de piso eligió el cliente?"]
    if not m2:
        preguntas.insert(0, "¿Cuántos m² de piso son?")
    return partidas, preguntas, sup


def bano(t, m2, clave):
    adaptado = clave == "adaptado"
    sup = ["Baño estándar: 10 días de maestro con ayudante como referencia del manual (8 a 12 días)."]
    b = dict(trabajo="bano", clave=clave)
    partidas = [
        partida("Demolición y retiro", PROTECCION + [
            "Desmontaje y retiro de artefactos sanitarios y accesorios existentes.",
            "Demolición controlada de revestimientos de piso y muro.",
            "Retiro de cañerías antiguas y acopio de escombros."],
            [obra_de_mano("maestro", 2), obra_de_mano("ayudante", 2)], **b),
        partida("Renovación de redes de agua y desagües", [
            "Cambio de cañerías de agua fría y caliente en PPR termofusionado.",
            "Renovación de desagües en PVC sanitario y llaves de paso.",
            "Prueba de presión antes de cerrar muros y piso."],
            [material("Cañería PPR 20 mm", "tubo ppr 20", 6, "unidad", "Tiras de 4 m; confirmar recorridos"),
             material("Fittings PPR", "fitting ppr", 1, "global"),
             material("Tubo PVC sanitario 110 mm", "tubo pvc 110", 1, "unidad"),
             material("Llave de paso", "llave de paso", 2, "unidad"),
             obra_de_mano("maestro", 2)], **b),
        partida("Impermeabilización de zona húmeda", [
            "Limpieza y preparación de la base.",
            "Aplicación de membrana líquida en dos manos cruzadas en piso y muros de ducha hasta 1,8 m.",
            "Refuerzo con malla en encuentros y prueba de estanqueidad."],
            [material("Membrana líquida", "membrana liquida", 8, "litro", "Referencia: 1 litro por m² por mano en 4 m²"),
             obra_de_mano("maestro", 1)], **b),
        partida("Suministro e instalación de revestimientos", [
            "Suministro de cerámica o porcelanato para piso y muros.",
            "Instalación con adhesivo y crucetas, con cortes en encuentros y artefactos.",
            "Fraguado de juntas y limpieza del revestimiento."],
            [material("Cerámica de muro", "ceramica muro", None, "m²", "Medir muros en la visita (+10 % merma)"),
             material("Cerámica de piso", "ceramica piso", None, "m²", "Medir piso en la visita (+10 % merma)"),
             material("Adhesivo cerámico", "adhesivo ceramico", None, "kg", "4,5 kg por m²"),
             material("Fragüe", "frague", None, "kg"),
             obra_de_mano("maestro", 4), obra_de_mano("ayudante", 4)], **b),
        partida("Suministro e instalación de artefactos y grifería", [
            "Instalación de WC, lavamanos y grifería con sus conexiones.",
            "Aplicación de sellos sanitarios en encuentros con revestimientos.",
            "Pruebas de funcionamiento y verificación de filtraciones."],
            [material("WC", "wc", 1, "unidad"), material("Lavamanos", "lavamanos", 1, "unidad"),
             material("Grifería de lavamanos", "griferia lavamanos", 1, "unidad"),
             material("Grifería de ducha", "griferia ducha", 1, "unidad"),
             material("Silicona sanitaria", "silicona sanitaria", 2, "unidad"),
             obra_de_mano("maestro", 1)], **b),
    ]
    if adaptado:
        partidas.append(partida("Adaptación para movilidad reducida", [
            "Ejecución de ducha a nivel de piso con pendiente hacia desagüe lineal.",
            "Instalación de barras de apoyo fijadas a muro sólido o con refuerzo interior.",
            "Definición de alturas de barras y artefactos con el usuario."],
            [material("Desagüe lineal", "desague lineal", 1, "unidad"),
             material("Barra de apoyo", "barra de apoyo", 2, "unidad"),
             obra_de_mano("maestro", 1)], **b))
    preguntas = ["¿Cuáles son las medidas del baño y el ancho de la puerta?",
                 "¿En qué estado están las cañerías y los desagües?",
                 "¿Qué artefactos y revestimientos eligió el cliente?"]
    if adaptado:
        preguntas.append("¿Quién usará el baño y a qué altura van las barras de apoyo?")
    return partidas, preguntas, sup


def techumbre(t, m2, clave):
    sup = []
    b = dict(trabajo="techumbre", clave=clave)
    if clave == "reparacion":
        partidas = [partida("Reparación de filtraciones en cubierta", [
            "Inspección de la cubierta e identificación de los puntos de filtración.",
            "Reemplazo de fijaciones, golillas y sellos deteriorados.",
            "Sellado de traslapos y encuentros con elementos salientes.",
            "Prueba con agua y revisión del interior."],
            [material("Tornillo para techo con golilla", "tornillo techo", 1, "caja"),
             material("Sellante para techumbre", "sellante techo", 2, "unidad"),
             obra_de_mano("maestro", 1), obra_de_mano("ayudante", 1)], **b)]
    else:
        planchas = arriba(m2 / 2.2) if m2 else None
        if m2:
            sup.append(f"Planchas: 2,2 m² útiles por plancha con traslapo: {planchas} planchas para {m2:g} m².")
        partidas = [partida("Cambio de cubierta de techumbre", [
            "Desmontaje y retiro de la cubierta deteriorada.",
            "Revisión del estado de costaneras y estructura de soporte.",
            "Instalación de fieltro asfáltico bajo la cubierta.",
            "Instalación de planchas con traslapo y fijaciones con golilla.",
            "Instalación de caballetes y sellado de encuentros."],
            [material("Plancha de zinc", "plancha zinc", planchas, "plancha", "Confirmar largo útil"),
             material("Fieltro asfáltico", "fieltro", max(1, arriba(m2 / 40)) if m2 else None, "rollo"),
             material("Tornillo para techo", "tornillo techo", max(1, arriba(m2 / 25)) if m2 else 1, "caja"),
             material("Caballete", "caballete zinc", None, "unidad", "Según el largo de la cumbrera"),
             obra_de_mano("maestro", dias(m2, 25)), obra_de_mano("ayudante", dias(m2, 25))], **b)]
    if re.search(r"canal|bajada", t):
        partidas.append(partida("Canales y bajadas de aguas lluvias", [
            "Revisión y limpieza de canales y bajadas.",
            "Reemplazo de tramos dañados y sellado de uniones.",
            "Prueba de escurrimiento."],
            [material("Canal de agua lluvia", "canal agua lluvia", None, "ml"), obra_de_mano("maestro", 1)], **b))
    preguntas = ["¿Cuántos m² de cubierta hay y qué pendiente tiene?", "¿En qué estado está la estructura?",
                 "¿Hay filtraciones activas y dónde?"]
    return partidas, preguntas, sup


def impermeabilizacion(t, m2, clave):
    sup = []
    asfaltica = clave == "asfaltica"
    litros = arriba(m2 * 2) if m2 else None
    if m2 and not asfaltica:
        sup.append(f"Membrana: 1 litro por m² por mano en 2 manos: {litros:g} L.")
    superficie_txt = f" en una superficie aproximada de {m2:g} m²" if m2 else ""
    if asfaltica:
        pasos = ["Limpieza de la superficie y reparación de fisuras.",
                 "Aplicación de imprimante asfáltico.",
                 f"Instalación de membrana asfáltica termofusionada con traslapos{superficie_txt}.",
                 "Refuerzo en encuentros con muros, desagües y elementos salientes.",
                 "Prueba de inundación y protección de la membrana."]
        items = [material("Membrana asfáltica", "membrana asfaltica", arriba(m2 * 1.15 / 10) if m2 else None, "rollo",
                          "Rollos de 10 m² con 15 % de traslapo"),
                 material("Imprimante asfáltico", "imprimante asfaltico", max(1, arriba(m2 / 10)) if m2 else None, "litro")]
    else:
        pasos = ["Limpieza de la superficie y reparación de fisuras.",
                 "Aplicación de imprimante.",
                 f"Aplicación de membrana líquida en dos manos cruzadas{superficie_txt}.",
                 "Refuerzo con malla en encuentros y puntos críticos.",
                 "Prueba de inundación antes de la terminación."]
        items = [material("Membrana líquida", "membrana liquida", litros, "litro", "2 manos a 1 L/m²"),
                 material("Malla de refuerzo", "malla fibra vidrio", 1, "rollo"),
                 material("Imprimante", "imprimante", max(1, arriba(m2 / 10)) if m2 else None, "litro")]
    items += [obra_de_mano("maestro", dias(m2, 20)), obra_de_mano("ayudante", dias(m2, 20))]
    partidas = [partida("Impermeabilización de superficies", pasos, items, trabajo="impermeabilizacion", clave=clave)]
    preguntas = ["¿De dónde viene la humedad: filtración, suelo, condensación o cañería?",
                 "¿Cuántos m² hay que impermeabilizar?", "¿Qué terminación va sobre la membrana?"]
    return partidas, preguntas, sup


def electricidad(t, m2, clave):
    puntos = numero(t, r"enchufes?|puntos?|interruptor(?:es)?|centros?")
    embutida = clave == "embutida"
    partidas = [partida("Adecuación y habilitación de instalaciones eléctricas", [
        "Ejecución de canalizaciones " + ("embutidas en muro" if embutida else "superficiales") +
        " para habilitar los puntos proyectados.",
        "Suministro e instalación de ductos, conductores, cajas y accesorios eléctricos.",
        "Conexión a la red existente, previa verificación de sus condiciones y capacidad.",
        "Revisión y pruebas de funcionamiento de los puntos habilitados."]
        + (["Reparación de muros picados y preparación para pintura."] if embutida else []),
        [material("Enchufe doble", "enchufe doble", puntos, "unidad"),
         material("Cable 2,5 mm", "cable 2.5 mm", None, "rollo", "Según recorridos"),
         material("Tubo conduit" if embutida else "Canaleta plástica", "tubo conduit" if embutida else "canaleta electrica",
                  None, "unidad", "Según recorridos"),
         material("Caja de distribución", "caja electrica", puntos, "unidad"),
         obra_de_mano("maestro", max(1, arriba((puntos or 4) / (4 if embutida else 6))))],
        trabajo="electricidad", clave=clave)]
    preguntas = ["¿Cuántos puntos nuevos o a cambiar hay?", "¿El tablero tiene protección diferencial?",
                 "¿Se necesita un circuito nuevo?"]
    return partidas, preguntas, [f"Electricidad: {4 if embutida else 6} puntos por día de maestro como referencia."]


def gasfiteria(t, m2, clave):
    partidas = [partida("Trabajos de gasfitería", [
        "Revisión del sistema y de los puntos a intervenir.",
        "Cambio de cañerías, llaves o artefactos según lo detectado en la visita.",
        "Sellado de uniones y conexiones.",
        "Prueba de presión o de funcionamiento y verificación de filtraciones."],
        [material("Cañería PPR 20 mm", "tubo ppr 20", None, "unidad", "Según recorridos"),
         material("Fittings PPR", "fitting ppr", 1, "global"),
         material("Llave de paso", "llave de paso", 1, "unidad"),
         material("Silicona sanitaria", "silicona sanitaria", 1, "unidad"),
         obra_de_mano("maestro", 1)], trabajo="gasfiteria", clave=clave)]
    preguntas = ["¿Qué se cambia: cañerías, desagües, llaves o artefactos?", "¿Hay una filtración localizada?"]
    return partidas, preguntas, []


def tabique(t, m2, clave):
    sup = []
    b = dict(trabajo="tabique", clave=clave)
    if clave == "ladrillo":
        ladrillos = arriba(m2 * 38) if m2 else None
        if m2:
            sup.append(f"Albañilería: 38 ladrillos fiscales por m²: {ladrillos} ladrillos para {m2:g} m².")
        partidas = [partida("Construcción de muro de albañilería", [
            "Preparación y acondicionamiento de la superficie existente.",
            "Traslado y distribución de materiales hacia el sector de intervención.",
            "Suministro e instalación de ladrillo fiscal mediante mortero de pega predosificado.",
            "Incorporación de elementos de anclaje conforme a las condiciones estructurales existentes.",
            "Aplicación de estuco cementicio y afinado de las superficies.",
            "Limpieza y retiro de residuos generados durante la ejecución."],
            [material("Ladrillo fiscal", "ladrillo fiscal", ladrillos, "unidad", "38 por m²"),
             material("Mortero de pega predosificado", "mortero pega", arriba(m2 * 1.2) if m2 else None, "saco"),
             material("Mortero de estuco", "mortero estuco", arriba(m2 * 1.5) if m2 else None, "saco",
                      "Estuco por ambas caras"),
             obra_de_mano("maestro", dias(m2, 4), "Referencia: 4 m² por día"),
             obra_de_mano("ayudante", dias(m2, 4))], **b)]
        preguntas = ["¿Qué largo y altura tiene el muro?", "¿Debe cumplir una resistencia al fuego?",
                     "¿La losa o estructura admite el peso del muro?"]
        return partidas, preguntas, sup
    placas = arriba(m2 * 2 * (1 + MERMA) / 2.88) if m2 else None
    if m2:
        sup.append(f"Placas: {m2:g} m² por ambas caras más 10 % de merma, en placas de 2,88 m²: {placas} placas.")
    partidas = [partida("Construcción de tabique de volcanita", [
        "Trazado e instalación de estructura de perfiles metálicos.",
        "Incorporación de aislación y refuerzos donde corresponda.",
        "Instalación de placas de volcanita por ambas caras.",
        "Tratamiento de juntas con huincha y pasta, y lijado para pintura."],
        [material("Placa de volcanita", "volcanita 15 mm", placas, "plancha"),
         material("Perfil montante", "perfil montante", arriba(m2 / 1.2) if m2 else None, "unidad"),
         material("Perfil canal", "perfil canal", max(2, arriba(m2 / 3)) if m2 else None, "unidad"),
         material("Tornillo para volcanita", "tornillo volcanita", 1, "caja"),
         material("Huincha y pasta para juntas", "pasta volcanita", 1, "tineta"),
         obra_de_mano("maestro", dias(m2, 12)), obra_de_mano("ayudante", dias(m2, 12))], **b)]
    preguntas = ["¿Cuántos metros lineales y qué altura tiene el tabique?", "¿Lleva aislación o es zona húmeda?"]
    return partidas, preguntas, sup


def mueble(t, m2, clave):
    partidas = [partida("Fabricación e instalación de mobiliario a medida", [
        "Fabricación de mobiliario en melamina de 18 mm con una distribución adaptada al recinto.",
        "Dimensionado, corte, armado de estructuras, puertas, repisas y divisiones.",
        "Instalación de tapacantos, bisagras, tiradores y herrajes.",
        "Montaje con nivelación, alineación, fijación y ajustes finales."],
        [material("Plancha de melamina 18 mm", "melamina 18 mm", None, "plancha",
                  "Según el despiece en planchas de 1830 x 2500 mm"),
         material("Tapacanto", "tapacanto", None, "rollo"),
         material("Bisagra cierre suave", "bisagra cierre suave", None, "unidad"),
         material("Corredera telescópica", "corredera telescopica", None, "unidad"),
         obra_de_mano("maestro", 2)], trabajo="mueble", clave=clave)]
    preguntas = ["¿Cuáles son las medidas del mueble?", "¿Cuántas puertas y cajones lleva?",
                 "¿Qué color de melamina eligió el cliente?"]
    return partidas, preguntas, []


def sistema_por_texto(trabajo, t):
    """El sistema que sugiere la descripción; el encargado lo puede cambiar."""
    reglas = {
        "pintura": [(r"fachad|exterior|frontis|reja", "exterior"),
                    (r"bano|cocina|logia|hongo|humed", "humedo")],
        "piso": [(r"por (?:un )?(?:piso )?(?:vinil|spc)", "spc"), (r"por (?:un )?(?:piso )?(?:flotante|laminad)", "flotante"),
                 (r"porcelan", "porcelanato"), (r"spc|vinil", "spc"), (r"flotante|laminad", "flotante")],
        "ceramica": [(r"porcelan", "porcelanato")],
        "bano": [(r"adapt|barra|movilidad|discapac|adulto mayor|silla de ruedas", "adaptado")],
        "techumbre": [(r"gotera|filtraci|repar", "reparacion")],
        "impermeabilizacion": [(r"terraza|losa|asfalt", "asfaltica")],
        "electricidad": [(r"embutid", "embutida")],
        "tabique": [(r"ladrillo|albanil|cortafuego", "ladrillo")],
    }
    for patron, clave in reglas.get(trabajo, []):
        if re.search(patron, t):
            return clave
    return None


RECETAS = [
    (r"bano|ducha|wc|lavamanos|tina", "bano", bano),
    (r"ceramic|porcelan|palmeta|azulej", "ceramica", ceramica),
    (r"vinil|flotante|laminad|piso|spc", "piso", piso),
    (r"techo|techumbre|cubierta de techo|gotera|zinc|teja|canaleta|canal de agua", "techumbre", techumbre),
    (r"impermeab|terraza|losa|filtraci|humedad", "impermeabilizacion", impermeabilizacion),
    (r"enchufe|electric|interruptor|tablero|luminaria", "electricidad", electricidad),
    (r"gasfit|caneria|llave|desague|lavaplatos", "gasfiteria", gasfiteria),
    (r"tabique|volcanita|cielo falso|drywall|ladrillo|albanil|cortafuego", "tabique", tabique),
    (r"mueble|closet|melamina|repisa|cubierta de cocina", "mueble", mueble),
    (r"pint|latex|esmalte|fachada|fisur|griet", "pintura", pintura),
]

LUGARES = ["living", "comedor", "cocina", "bano", "dormitorio", "pasillo", "logia", "terraza", "fachada",
           "departamento", "casa", "oficina"]
NOMBRE_LUGAR = {"bano": "baño"}


def titulo_profesional(trabajos, t):
    """Nombre del trabajo para el documento: el del sistema, no el texto tal como se escribió."""
    if not trabajos:
        return "Trabajos de construcción y reparación"
    nombres = [TRABAJOS[c]["sistemas"][s]["titulo"] for c, s in trabajos]
    titulo = nombres[0]
    if len(nombres) > 1 and len(titulo) + len(nombres[1]) + 3 <= 64:
        titulo += " y " + nombres[1][0].lower() + nombres[1][1:]
    lugares = [NOMBRE_LUGAR.get(l, l) for l in LUGARES if re.search(rf"\b{l}", t)]
    if lugares and trabajos[0][0] != "bano" and trabajos[0][1] != "exterior":
        for extra in (" en " + " y ".join(lugares[:2]), " en " + lugares[0], " – " + lugares[0]):
            if len(titulo) + len(extra) <= 64:
                titulo += extra
                break
    return titulo[:64]


def extras(t):
    """Lo que Fix Master agrega a toda obra: gasto menor, traslado y retiro de escombros."""
    lista = [{"tipo": "gasto", "nombre": "Gasto menor", "buscar": None, "cantidad": 1, "unidad": "global",
              "precio": TARIFAS["gasto menor"], "nota": "Discos, brocas, tornillos, cinta y bolsas",
              "incluir": True},
             {"tipo": "transporte", "nombre": "Traslado de materiales y herramientas", "buscar": None,
              "cantidad": 1, "unidad": "global", "precio": None, "nota": "Flete o viajes a la obra", "incluir": True}]
    lista.append({"tipo": "retiro", "nombre": "Retiro de escombros a botadero autorizado", "buscar": None,
                  "cantidad": 1, "unidad": "viaje", "precio": None, "nota": "Por viaje de camión",
                  "incluir": bool(re.search(r"retir|demol|cambi|remodel|bano|sacar", t))})
    return lista


def detectar(t):
    """[(trabajo, receta)] que pide la descripción, en orden de ejecución."""
    usadas = []
    solo_pintura = re.search(r"pint|esmalte|latex", t) and not re.search(
        r"remodel|ducha|wc|artefact|ceramic|porcelan|griferi|renov|cambio de bano|adapt", t)
    for patron, trabajo, receta in RECETAS:
        if not re.search(patron, t) or trabajo in [u[0] for u in usadas]:
            continue
        if trabajo == "bano" and solo_pintura:
            continue  # «pintar el cielo del baño» es pintura, no una remodelación
        if trabajo == "piso" and re.search(r"porcelan", t) and re.search(r"\bpiso", t):
            usadas = [u for u in usadas if u[0] != "ceramica"]  # porcelanato de piso va como sistema de piso
        if trabajo == "piso" and any(u[0] == "bano" for u in usadas):
            continue
        if trabajo == "piso" and any(u[0] == "ceramica" for u in usadas) and \
                not re.search(r"vinil|flotante|laminad|spc", t):
            continue  # «cerámica de piso» es revestimiento cerámico, no un piso flotante
        if trabajo == "ceramica" and re.search(r"porcelan", t) and re.search(r"\bpiso", t) and \
                not re.search(r"muro|bano", t):
            continue
        usadas.append((trabajo, receta))
    return usadas


def armar(descripcion, m2=None, elegidos=None):
    """{titulo, trabajos, partidas, extras, preguntas, supuestos, superficie} para una descripción.

    elegidos: {trabajo: sistema} que el encargado cambió en la pantalla.
    """
    t = normal(descripcion)
    m2 = m2 or superficie(descripcion)
    elegidos = elegidos or {}
    partidas, preguntas, supuestos, trabajos = [], [], [], []
    for trabajo, receta in detectar(t):
        clave = sistemas.sistema(trabajo, elegidos.get(trabajo) or sistema_por_texto(trabajo, t))
        trabajos.append((trabajo, clave))
        p, q, s = receta(t, m2, clave)
        partidas += p
        preguntas += [x for x in q if x not in preguntas]
        supuestos += s
    if not partidas:
        partidas = [partida("Trabajo a definir en visita", ["Trabajo que se define en la visita técnica."],
                            [obra_de_mano("maestro", 1, "Ajustar después de la visita")])]
        preguntas = ["¿Qué trabajo hay que hacer exactamente y en qué superficie?"]
    # Decimales con coma, como se escriben en Chile («43,7 m²», no «43.7 m²»).
    coma = lambda x: re.sub(r"(?<=\d)\.(?=\d)", ",", x)
    supuestos = [coma(x) for x in supuestos]
    for p in partidas:
        p["pasos"] = [coma(x) for x in p["pasos"]]
        p["descripcion"] = coma(p["descripcion"])
    supuestos.append("Los materiales se compran en envases completos y llevan su merma.")
    supuestos.append("Las tarifas de mano de obra son la referencia interna de Fix Master y se pueden cambiar.")
    return {"titulo": titulo_profesional(trabajos, t),
            "trabajos": [{"trabajo": c, "nombre": TRABAJOS[c]["nombre"], "sistema": s,
                          "opciones": sistemas.opciones(c)} for c, s in trabajos],
            "partidas": partidas[:12], "extras": extras(t), "preguntas": preguntas[:6],
            "supuestos": supuestos[:8], "superficie": m2}


# ------------------------------------------------------------------ redacción

def pesos_texto(valor):
    return "$" + f"{int(valor):,}".replace(",", ".")


def modalidad_pago(neto):
    """Etapas de pago según el tamaño del proyecto, como en las cotizaciones de Fix Master."""
    if neto and neto > 6_000_000:
        return [{"etapa": "Primer pago", "porcentaje": 40, "momento": "al aceptar el presupuesto"},
                {"etapa": "Segundo pago", "porcentaje": 30, "momento": "al completar el 50 % de avance de los trabajos"},
                {"etapa": "Tercer pago", "porcentaje": 30, "momento": "contra finalización y entrega de los trabajos"}]
    return [{"etapa": "Primer pago", "porcentaje": 50,
             "momento": "de anticipo al aceptar el presupuesto, para la programación y adquisición de materiales"},
            {"etapa": "Segundo pago", "porcentaje": 50, "momento": "contra finalización y entrega de los trabajos"}]


def plazo_texto(dias_obra):
    if dias_obra <= 1:
        return "Los trabajos se realizarán en una jornada laboral, sujeto a las condiciones técnicas del lugar."
    return (f"Se establece un plazo estimado de {dias_obra} días hábiles para la ejecución de los trabajos, "
            "contados desde la fecha de inicio coordinada entre las partes, sujeto a la disponibilidad de "
            "materiales y a los tiempos de secado y fraguado.")


def informe(notas, partidas, elegidos):
    """Informe técnico de evaluación a partir de lo observado en la visita."""
    notas = " ".join((notas or "").split()).rstrip(".")
    parrafos = []
    if notas:
        parrafos.append(f"Tras la visita técnica realizada al inmueble, se constató lo siguiente: {notas[0].lower() + notas[1:]}.")
    else:
        parrafos.append("Tras la visita técnica realizada al inmueble, se evaluaron las condiciones de los "
                        "recintos y elementos a intervenir.")
    for trabajo, clave in elegidos:
        s = sistemas.datos(trabajo, clave)
        parrafos.append(f"Para {TRABAJOS[trabajo]['nombre'].lower()} se propone {s['nombre'].lower()}: "
                        + " ".join(v[0].lower() + v[1:] for v in s["ventajas"][:1]))
    nombres = [p["nombre"].lower() for p in partidas[:3]]
    conclusion = ("De acuerdo con las condiciones observadas durante la visita, se recomienda ejecutar "
                  + (", ".join(nombres[:-1]) + " y " + nombres[-1] if len(nombres) > 1 else nombres[0] if nombres else
                     "los trabajos descritos")
                  + ", con el propósito de recuperar la funcionalidad y las condiciones de terminación de los recintos.")
    return {"texto": parrafos, "conclusion": conclusion}


def redactar(datos):
    """Propuesta con la estructura de las cotizaciones de Fix Master.

    datos: {titulo, comuna, plazo, neto, superficie, notas, informe, garantia_meses, vigencia_dias,
            partidas:[{nombre, descripcion, pasos, trabajo, sistema, items}]}
    """
    partidas = datos.get("partidas", [])
    elegidos = []
    for p in partidas:
        if p.get("trabajo") in TRABAJOS and (p["trabajo"], sistemas.sistema(p["trabajo"], p.get("sistema"))) not in elegidos:
            elegidos.append((p["trabajo"], sistemas.sistema(p["trabajo"], p.get("sistema"))))
    alcance = []
    for p in partidas:
        pasos = [x for x in (p.get("pasos") or []) if x.strip()]
        if not pasos:
            pasos = [x.strip() + ("" if x.strip().endswith(".") else ".")
                     for x in re.split(r"(?<=\.)\s+|;\s*", p.get("descripcion") or "") if x.strip()]
        alcance.append({"partida": p["nombre"], "pasos": pasos or ["Según lo conversado en la visita técnica."]})
    condiciones = ["El presupuesto contempla el suministro de materiales, mano de obra, herramientas, equipos e "
                   "insumos necesarios para la correcta ejecución de los trabajos descritos."]
    if datos.get("superficie"):
        condiciones.append("Las cantidades indicadas corresponden a superficies aproximadas, sujetas a verificación "
                           "en terreno antes del inicio de los trabajos.")
    for trabajo, clave in elegidos:
        condiciones += [c for c in sistemas.datos(trabajo, clave)["condiciones"] if c not in condiciones]
    condiciones += ["En caso de detectarse daños ocultos o condiciones que requieran intervenciones adicionales, "
                    "estos serán informados y presupuestados para su aprobación previa.",
                    "Se considera el retiro de residuos derivados de los trabajos y la limpieza general de las "
                    "áreas intervenidas."]
    meses = datos.get("garantia_meses", 12)
    exclusiones = ["Daños ocasionados por uso inadecuado, intervenciones de terceros o falta de mantención.",
                   "Fallas provenientes de instalaciones preexistentes ajenas a los trabajos ejecutados."]
    for trabajo, clave in elegidos:
        exclusiones += [g for g in sistemas.datos(trabajo, clave)["garantia"] if g not in exclusiones]
    etapas = modalidad_pago(datos.get("neto") or 0)
    salida = {
        "informe": informe(datos.get("notas"), partidas, elegidos) if datos.get("informe") else None,
        "alcance": alcance[:12],
        "condiciones": condiciones[:10],
        "plazo": plazo_texto(int(datos.get("plazo") or 1)),
        "garantia": f"{meses} meses por defectos atribuibles a la ejecución de los trabajos, contados desde la "
                    "recepción de la obra.",
        "exclusiones_garantia": exclusiones[:6],
        "pago": etapas,
        "vigencia": f"{datos.get('vigencia_dias', 10)} días corridos desde su emisión.",
    }
    return salida
