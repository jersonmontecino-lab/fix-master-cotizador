"""PDF interno y PDF comercial del presupuesto.

El comercial sigue el formato de las cotizaciones de Fix Master: encabezado de la empresa,
datos de la obra, informe técnico (si se pidió), alcance por partida con sus pasos, valor
total (y por partida, si se pidió), condiciones generales, garantía, modalidad de pago,
vigencia, datos de transferencia y firma. Nunca incluye precios unitarios, costos de compra,
recargo, margen ni el respaldo de los precios.
"""
from datetime import date
from io import BytesIO
from pathlib import Path

from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from servicio import empresa
from servicio.logica import calcular

MARCA = Path(__file__).resolve().parent / "marca.png"
# Logo oficial verde, para fondo blanco (el de marca.png tiene las letras blancas).
MARCA_CLARA = Path(__file__).resolve().parent / "marca-clara.png"
VERDE_OSCURO = (0.09, 0.22, 0.0)
NARANJO = (0.91, 0.40, 0.17)
TINTA = (0.08, 0.13, 0.10)
ALTO, ANCHO = 842, 595


def moneda(n):
    return "$ " + f"{n:,}".replace(",", ".")


def cantidad(p):
    valor = f"{p.cantidad.normalize():f}".replace(".", ",")
    plural = {"día": "días", "unidad": "unidades"}.get(p.unidad, p.unidad)
    return f"{valor} {plural if p.cantidad != 1 else p.unidad}"


class Hoja:
    """Lienzo con salto de página automático."""

    def __init__(self, titulo, etiqueta):
        self.memoria = BytesIO()
        self.pdf = Canvas(self.memoria, pagesize=(ANCHO, ALTO))
        self.pdf.setTitle(f"Fix Master | {titulo}")
        self.pdf.setAuthor("Fix Master")
        self.pdf.setCreator("Fix Master Cotizador")
        self.etiqueta = etiqueta
        self.pagina = 0
        self.nueva()

    def nueva(self):
        if self.pagina:
            self.pdf.showPage()
        self.pagina += 1
        p = self.pdf
        p.setFillColorRGB(*VERDE_OSCURO)
        p.rect(0, ALTO - 95, ANCHO, 95, fill=1, stroke=0)
        p.drawImage(str(MARCA), 40, ALTO - 78, 165, 60, mask="auto")
        p.setFillColorRGB(1, 1, 1)
        p.setFont("Helvetica-Bold", 12)
        p.drawRightString(555, ALTO - 43, self.etiqueta)
        p.setFont("Helvetica", 10)
        p.drawRightString(555, ALTO - 62, date.today().strftime("%d-%m-%Y") + "  ·  Pesos chilenos")
        p.setFillColorRGB(*NARANJO)
        p.rect(0, ALTO - 99, ANCHO, 4, fill=1, stroke=0)
        p.setFillColorRGB(*TINTA)
        p.setFont("Helvetica", 8)
        p.drawRightString(555, 30, f"Página {self.pagina}")
        self.y = ALTO - 135

    def espacio(self, alto):
        if self.y - alto < 70:
            self.nueva()

    def texto(self, x, texto, tam=10, negrita=False, derecha=False, ancho=500):
        fuente = "Helvetica-Bold" if negrita else "Helvetica"
        texto = str(texto)
        tam = min(tam, tam * ancho / max(1, self.pdf.stringWidth(texto, fuente, tam)))
        self.pdf.setFont(fuente, tam)
        self.pdf.setFillColorRGB(*TINTA)
        (self.pdf.drawRightString if derecha else self.pdf.drawString)(x, self.y, texto)

    def parrafo(self, texto, tam=10, ancho=515):
        for linea in simpleSplit(" ".join(texto.split()), "Helvetica", tam, ancho):
            self.espacio(tam + 5)
            self.texto(40, linea, tam)
            self.y -= tam + 5

    def franja(self, y, alto, color):
        self.pdf.setFillColorRGB(*color)
        self.pdf.rect(32, y, 531, alto, fill=1, stroke=0)

    def cerrar(self):
        self.pdf.save()
        return self.memoria.getvalue()


def generar(obra, comercial):
    if comercial:
        return cotizacion(obra)
    datos = calcular(obra)
    hoja = Hoja(obra.titulo, f"Presupuesto interno {obra.codigo}".strip())
    hoja.texto(40, obra.titulo, 17, True)
    hoja.y -= 24
    cliente = obra.cliente
    lugar = " · ".join(x for x in [cliente.nombre or "Cliente por definir", cliente.comuna] if x)
    hoja.texto(40, lugar, 11, True)
    hoja.y -= 18
    hoja.texto(40, f"Plazo estimado: {obra.plazo} días de trabajo")
    hoja.y -= 30
    tabla(hoja, obra, datos, comercial)
    totales = [("Costo", "costo"), (f"Recargo sobre costo ({obra.recargo} %)", "recargo"),
               ("Neto", "neto"), (f"IVA ({obra.iva} %)", "impuesto"), ("Total", "total")]
    hoja.espacio(25 * len(totales) + 40)
    hoja.y -= 10
    for nombre, clave in totales:
        if clave == "total":
            hoja.pdf.setFillColorRGB(1, 0.92, 0.86)
            hoja.pdf.rect(300, hoja.y - 7, 263, 23, fill=1, stroke=0)
        hoja.texto(310, nombre, 11, True, ancho=150)
        hoja.texto(555, moneda(datos[clave]), 11, True, True, 120)
        hoja.y -= 23
    hoja.y -= 6
    hoja.texto(40, f"Margen sobre la venta neta: {datos['margen']:.2f} %".replace(".", ","), 10, True)
    hoja.y -= 15
    hoja.texto(40, "El margen depende de que se hayan incluido todos los costos.", 9)
    hoja.y -= 35
    hoja.espacio(60)
    hoja.texto(40, "Condiciones", 12, True)
    hoja.y -= 20
    hoja.parrafo(obra.condiciones)
    respaldo(hoja, obra)
    return hoja.cerrar()


# ------------------------------------------------------------------ cotización comercial

GRIS = (0.35, 0.38, 0.36)


class Cotizacion(Hoja):
    """Hoja blanca con el encabezado de Fix Master en cada página."""

    def __init__(self, obra, datos_empresa):
        self.empresa = datos_empresa
        self.codigo = obra.codigo
        super().__init__(obra.titulo, "Cotización")

    def nueva(self):
        if self.pagina:
            self.pdf.showPage()
        self.pagina += 1
        p, e = self.pdf, self.empresa
        p.drawImage(str(MARCA_CLARA), ANCHO - 40 - 124, ALTO - 88, 124, 45, mask="auto")
        centro = (40 + ANCHO - 170) / 2
        p.setFillColorRGB(*TINTA)
        p.setFont("Helvetica-Bold", 10.5)
        nombre = e.razon_social
        if p.stringWidth(nombre, "Helvetica-Bold", 10.5) > 360:
            corte = nombre.rfind(" ", 0, len(nombre) // 2 + 8)
            p.drawCentredString(centro, ALTO - 48, nombre[:corte])
            p.drawCentredString(centro, ALTO - 61, nombre[corte + 1:])
            y = ALTO - 74
        else:
            p.drawCentredString(centro, ALTO - 52, nombre)
            y = ALTO - 66
        p.setFont("Helvetica", 8.5)
        for linea in (e.direccion, e.telefonos):
            if linea:
                p.drawCentredString(centro, y, linea)
                y -= 11
        p.setStrokeColorRGB(*NARANJO)
        p.setLineWidth(1.2)
        p.line(40, ALTO - 100, ANCHO - 40, ALTO - 100)
        p.setFillColorRGB(*GRIS)
        p.setFont("Helvetica", 8)
        pie = f"Cotización {self.codigo}  ·  " if self.codigo else ""
        p.drawString(40, 30, pie + "Valores en pesos chilenos")
        p.drawRightString(555, 30, f"Página {self.pagina}")
        self.y = ALTO - 125

    def parrafo(self, texto, tam=10, ancho=515, x=40, negrita=False):
        fuente = "Helvetica-Bold" if negrita else "Helvetica"
        for linea in simpleSplit(" ".join(str(texto).split()), fuente, tam, ancho):
            self.espacio(tam + 5)
            self.pdf.setFont(fuente, tam)
            self.pdf.setFillColorRGB(*TINTA)
            self.pdf.drawString(x, self.y, linea)
            self.y -= tam + 4.5

    def seccion(self, texto, tam=11.5):
        self.espacio(50)
        self.y -= 8
        self.texto(40, texto, tam, True)
        self.y -= 18

    def vineta(self, texto, marca="•", x=52, sangria=12, tam=10, fuente_marca="Helvetica"):
        lineas = simpleSplit(" ".join(str(texto).split()), "Helvetica", tam, 555 - x - sangria)
        for n, linea in enumerate(lineas):
            self.espacio(tam + 5)
            if n == 0:
                self.pdf.setFont(fuente_marca, tam - (1 if fuente_marca != "Helvetica" else 0))
                self.pdf.setFillColorRGB(*TINTA)
                self.pdf.drawString(x, self.y, marca)
            self.pdf.setFont("Helvetica", tam)
            self.pdf.drawString(x + sangria, self.y, linea)
            self.y -= tam + 4.5


def visto(pdf, x, y):
    """Marca ✓ dibujada como trazo: no depende de que el visor tenga la fuente ZapfDingbats."""
    pdf.setStrokeColorRGB(*NARANJO)
    pdf.setLineWidth(1.8)
    pdf.setLineCap(1)
    pdf.setLineJoin(1)
    camino = pdf.beginPath()
    camino.moveTo(x, y + 3.5)
    camino.lineTo(x + 3.2, y + 0.3)
    camino.lineTo(x + 9, y + 7.5)
    pdf.drawPath(camino, stroke=1, fill=0)
    pdf.setLineCap(0)
    pdf.setLineJoin(0)


def repartir(neto, montos):
    """Neto repartido entre grupos en proporción a su costo; la suma da el neto exacto."""
    total = sum(montos) or 1
    partes = [neto * m // total for m in montos]
    if partes:
        partes[partes.index(max(partes))] += neto - sum(partes)
    return partes


def alcance_sin_propuesta(obra):
    """Si no hay propuesta redactada, el alcance son las partidas agrupadas."""
    grupos = {}
    for p in obra.partidas:
        if p.tipo in ("mano de obra", "gasto"):
            continue
        grupos.setdefault(p.grupo or "Trabajos considerados", []).append(f"{p.nombre}.")
    return [{"partida": g, "pasos": pasos} for g, pasos in grupos.items()]


def cotizacion(obra):
    datos = calcular(obra)
    e, _ = empresa.cargar()
    hoja = Cotizacion(obra, e)
    p = obra.propuesta

    # Datos de la obra, en una tabla como la de las cotizaciones de Fix Master.
    filas = [("Cliente", obra.cliente.nombre or "Por definir", "Fecha presupuesto", date.today().strftime("%d/%m/%Y")),
             ("Obra", obra.titulo, "Comuna", obra.cliente.comuna or "Por definir"),
             ("Maestro de obra", obra.maestro or e.maestro, "Ayudantes", obra.ayudantes or e.ayudantes)]
    alto = 20
    hoja.pdf.setStrokeColorRGB(0.75, 0.77, 0.74)
    hoja.pdf.setLineWidth(0.6)
    for etiqueta1, valor1, etiqueta2, valor2 in filas:
        y = hoja.y - 6
        hoja.pdf.setFillColorRGB(0.95, 0.96, 0.94)
        hoja.pdf.rect(40, y, 95, alto, fill=1, stroke=1)
        hoja.pdf.rect(340, y, 95, alto, fill=1, stroke=1)
        hoja.pdf.rect(135, y, 205, alto, fill=0, stroke=1)
        hoja.pdf.rect(435, y, 120, alto, fill=0, stroke=1)
        hoja.texto(46, etiqueta1, 9, True, ancho=85)
        hoja.texto(141, valor1, 9, ancho=193)
        hoja.texto(346, etiqueta2, 9, True, ancho=85)
        hoja.texto(441, valor2, 9, ancho=108)
        hoja.y -= alto
    hoja.y -= 18

    if p and p.informe:
        hoja.espacio(80)
        hoja.pdf.setFont("Helvetica-Bold", 12)
        hoja.pdf.drawCentredString(ANCHO / 2, hoja.y, "INFORME TÉCNICO DE EVALUACIÓN")
        hoja.y -= 20
        for parrafo in p.informe.texto:
            hoja.parrafo(parrafo)
            hoja.y -= 5
        if p.informe.conclusion:
            hoja.espacio(30)
            hoja.texto(40, "Conclusión técnica:", 10, True)
            hoja.y -= 15
            hoja.parrafo(p.informe.conclusion)
        hoja.y -= 8

    hoja.espacio(70)
    hoja.y -= 12
    hoja.texto(40, "Presupuesto", 18, True)
    hoja.y -= 24
    hoja.texto(40, "Alcance de los trabajos", 11.5, True)
    hoja.y -= 18
    alcance = [{"partida": a.partida, "pasos": a.pasos} for a in p.alcance] if p and p.alcance else \
        alcance_sin_propuesta(obra)
    for a in alcance:
        hoja.espacio(34)
        visto(hoja.pdf, 42, hoja.y)
        hoja.texto(56, a["partida"], 10.5, True, ancho=495)
        hoja.y -= 16
        for paso in a["pasos"]:
            hoja.vineta(paso, "o", x=66, sangria=12, tam=9.5)
        hoja.y -= 6

    # Valor: un total único, como en las cotizaciones reales; por partida solo si se pidió.
    if p and p.valor_por_partida:
        grupos = {}
        for partida, monto in zip(obra.partidas, datos["importes"]):
            grupos[partida.grupo or "Otros"] = grupos.get(partida.grupo or "Otros", 0) + monto
        nombres = list(grupos)
        valores = repartir(datos["neto"], [grupos[n] for n in nombres])
        hoja.seccion("Valor por partida", 11)
        sufijo = " + IVA" if obra.iva else ""
        for nombre, valor in zip(nombres, valores):
            hoja.espacio(18)
            hoja.texto(52, nombre, 9.5, ancho=360)
            hoja.texto(555, moneda(valor) + sufijo, 9.5, True, True, 150)
            hoja.y -= 16
        hoja.y -= 4
    totales = [("Neto", "neto"), (f"IVA {obra.iva:g} %", "impuesto"), ("Total", "total")] if obra.iva \
        else [("Total", "total")]
    hoja.espacio(24 * len(totales) + 30)
    hoja.y -= 6
    hoja.texto(40, "Valor de los trabajos", 11.5, True)
    for nombre, clave in totales:
        if clave == "total":
            hoja.pdf.setFillColorRGB(1, 0.92, 0.86)
            hoja.pdf.rect(330, hoja.y - 7, 225, 22, fill=1, stroke=0)
        hoja.texto(340, nombre, 11, True, ancho=110)
        hoja.texto(549, moneda(datos[clave]), 11, True, True, 120)
        hoja.y -= 22
    hoja.y -= 6

    hoja.seccion("CONDICIONES GENERALES")
    condiciones = list(p.condiciones) if p and p.condiciones else [obra.condiciones]
    for n, c in enumerate(condiciones, 1):
        hoja.vineta(c, f"{n}.", x=44, sangria=16, tam=9.5)
    hoja.y -= 4
    hoja.espacio(40)
    hoja.texto(40, "Plazo de ejecución", 10, True)
    hoja.y -= 15
    hoja.parrafo(p.plazo if p and p.plazo else f"Se estima un plazo de {obra.plazo} días hábiles de trabajo.", 9.5)

    if p and p.garantia:
        hoja.seccion("GARANTÍA DE LOS TRABAJOS")
        hoja.parrafo(f"{e.nombre_garantia} contempla una garantía de {p.garantia}", 9.5)
        if p.exclusiones_garantia:
            hoja.y -= 3
            hoja.texto(40, "La garantía no cubre:", 9.5, True)
            hoja.y -= 14
            for x in p.exclusiones_garantia:
                hoja.vineta(x, "•", x=52, tam=9.5)

    if p and p.pago:
        hoja.seccion("MODALIDAD DE PAGO")
        montos = repartir(datos["total"], [e2.porcentaje for e2 in p.pago])
        for etapa, monto in zip(p.pago, montos):
            hoja.vineta(f"{etapa.etapa}: {etapa.porcentaje} % ({moneda(monto)}) {etapa.momento}.", "•", x=52, tam=9.5)
    if p and p.vigencia:
        hoja.y -= 4
        hoja.espacio(20)
        hoja.texto(40, "Vigencia del presupuesto: ", 9.5, True)
        hoja.texto(170, p.vigencia, 9.5, ancho=385)
        hoja.y -= 16

    if e.banco and e.numero_cuenta:
        hoja.seccion("DATOS DE TRANSFERENCIA", 10.5)
        for etiqueta, valor in [("Titular", e.razon_social.split(" CONSTRU")[0]), ("RUT", e.rut),
                                ("Banco", e.banco), ("Tipo de cuenta", e.tipo_cuenta),
                                ("N° de cuenta", e.numero_cuenta), ("Correo", e.correo_pagos)]:
            if valor:
                hoja.espacio(14)
                hoja.texto(52, etiqueta, 9, True, ancho=90)
                hoja.texto(150, valor, 9, ancho=400)
                hoja.y -= 13

    # Firma
    hoja.espacio(95)
    hoja.y -= 50
    hoja.pdf.setStrokeColorRGB(*TINTA)
    hoja.pdf.setLineWidth(0.7)
    hoja.pdf.line(330, hoja.y + 12, 540, hoja.y + 12)
    hoja.pdf.setFont("Helvetica-Bold", 10)
    hoja.pdf.setFillColorRGB(*TINTA)
    hoja.pdf.drawCentredString(435, hoja.y, e.firmante)
    hoja.y -= 13
    hoja.pdf.setFont("Helvetica", 9)
    for linea in (e.cargo, e.nombre_garantia):
        if linea:
            hoja.pdf.drawCentredString(435, hoja.y, linea)
            hoja.y -= 12
    return hoja.cerrar()


def tabla(hoja, obra, datos, comercial):
    columnas = [(40, "Trabajos considerados"), (555, "Cantidad")] if comercial else \
        [(40, "Partida"), (340, "Cantidad"), (450, "Unitario"), (555, "Importe")]

    def encabezado():
        for x, t in columnas:
            hoja.texto(x, t, 10, True, x != 40)
        hoja.y -= 22

    encabezado()
    grupo = None
    for i, (p, monto) in enumerate(zip(obra.partidas, datos["importes"])):
        if hoja.y < 110:
            hoja.nueva()
            encabezado()
        if p.grupo and p.grupo != grupo:
            grupo = p.grupo
            hoja.y -= 4
            hoja.texto(40, grupo, 10, True)
            hoja.y -= 18
        if i % 2 == 0:
            hoja.franja(hoja.y - 7, 22, (0.95, 0.95, 0.92))
        sangria = 50 if p.grupo else 40
        hoja.texto(sangria, p.nombre, ancho=(400 if comercial else 220) - (sangria - 40))
        hoja.texto(555 if comercial else 340, cantidad(p), 9, False, True, 90)
        if not comercial:
            hoja.texto(450, moneda(p.precio), 9, False, True, 95)
            hoja.texto(555, moneda(monto), 9, False, True, 95)
        hoja.y -= 22


def respaldo(hoja, obra):
    """Página interna: de dónde sale cada precio."""
    hoja.nueva()
    hoja.texto(40, "Respaldo de precios · uso interno", 15, True)
    hoja.y -= 26
    for p in obra.partidas:
        hoja.espacio(40)
        hoja.texto(40, f"{p.nombre} · {p.tipo}" + (f" · {p.grupo}" if p.grupo else ""), 10, True)
        hoja.y -= 15
        hoja.parrafo(p.fuente or "Sin respaldo registrado: valor ingresado a mano.", 9, 500)
        hoja.y -= 6
    hoja.espacio(30)
    hoja.parrafo("No compartir con el cliente. Confirmar vigencia, stock y despacho antes de comprar.", 9)
