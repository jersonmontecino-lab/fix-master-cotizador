"""API de Fix Master Cotizador.

Ejecutar desde la raíz del repositorio:
    python -m uvicorn servicio.main:app --port 8000
"""
import json
import logging
import time
from decimal import Decimal
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from servicio import armado, empresa, guia, modelo, pdf, precios
from servicio.logica import Obra, calcular, costo_efectivo
from servicio.seguridad import EntradaRechazada

VERSION = "4.0"
logging.basicConfig(level=logging.INFO, format="%(message)s")
REGISTRO = logging.getLogger("fixmaster.api")

app = FastAPI(
    title="Fix Master Cotizador",
    version=VERSION,
    description="Presupuestos de obra con guía del manual, buscador de precios y PDF interno y comercial.",
)
app.add_middleware(TrustedHostMiddleware,
                   allowed_hosts=["127.0.0.1", "localhost", "testserver", "api"])


def error(estado, codigo, mensaje):
    return JSONResponse({"codigo": codigo, "mensaje": mensaje}, status_code=estado)


@app.middleware("http")
async def trazar(request: Request, siguiente):
    """Cada respuesta lleva X-Consulta; el registro guarda ruta, estado y duración, nunca el cuerpo."""
    codigo = uuid4().hex[:12]
    inicio = time.perf_counter()
    respuesta = await siguiente(request)
    respuesta.headers["X-Consulta"] = codigo
    respuesta.headers["Cache-Control"] = "no-store"
    REGISTRO.info(json.dumps({"evento": "peticion", "id": codigo, "metodo": request.method,
                              "ruta": request.url.path, "estado": respuesta.status_code,
                              "ms": round((time.perf_counter() - inicio) * 1000)}))
    return respuesta


@app.exception_handler(RequestValidationError)
async def entrada_invalida(request, exc):
    if any(e.get("type") == "json_invalid" for e in exc.errors()):
        return error(422, "entrada_invalida", "El cuerpo no es JSON válido en UTF-8.")
    campos = sorted({".".join(str(p) for p in e["loc"][1:]) for e in exc.errors() if len(e["loc"]) > 1})
    return error(422, "entrada_invalida", "Revisa estos campos: " + (", ".join(campos) or "cuerpo") + ".")


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc):
    codigos = {400: "entrada_invalida", 404: "no_encontrado", 405: "metodo_no_permitido",
               409: "falta_revision"}
    mensajes = {400: "El cuerpo no es JSON válido en UTF-8.", 404: "No existe ese recurso.",
                405: "Ese método no está permitido en esta ruta."}
    mensaje = mensajes.get(exc.status_code, str(exc.detail))
    return error(exc.status_code, codigos.get(exc.status_code, "error"), mensaje)


@app.exception_handler(EntradaRechazada)
async def rechazada(request, exc):
    return error(422, exc.codigo, exc.mensaje)


@app.exception_handler(modelo.ModeloNoDisponible)
async def sin_modelo(request, exc):
    return error(503, "modelo_no_disponible",
                 f"El modelo no está disponible: {exc.motivo}. Puedes seguir con las partidas a mano.")


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Pregunta(Entrada):
    pregunta: str = Field(min_length=1, max_length=500)


class Solicitud(Entrada):
    descripcion: str = Field(min_length=3, max_length=500)


class Trabajo(Entrada):
    descripcion: str = Field(min_length=3, max_length=500)
    superficie: float | None = Field(default=None, gt=0, le=100000)
    # Sistema constructivo elegido por tipo de trabajo, p. ej. {"piso": "porcelanato"}.
    sistemas: dict[str, Annotated[str, Field(max_length=20, pattern=r"^[a-z]+$")]] = Field(default_factory=dict, max_length=12)


class ItemRedaccion(Entrada):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)
    tipo: str = Field(default="material", max_length=20)
    nombre: str = Field(min_length=1, max_length=54, pattern=r"^[^\x00-\x1f<>]+$")
    cantidad: float | None = Field(default=None, ge=0, le=100000)
    unidad: str = Field(default="", max_length=10)


class PartidaRedaccion(Entrada):
    nombre: str = Field(min_length=1, max_length=54, pattern=r"^[^\x00-\x1f<>]+$")
    descripcion: str = Field(default="", max_length=700, pattern=r"^[^\x00-\x1f<>]*$")
    pasos: list[Annotated[str, Field(max_length=240, pattern=r"^[^\x00-\x1f<>]*$")]] = Field(default_factory=list, max_length=10)
    trabajo: str = Field(default="", max_length=30, pattern=r"^[a-z]*$")
    sistema: str = Field(default="", max_length=20, pattern=r"^[a-z]*$")
    items: list[ItemRedaccion] = Field(default_factory=list, max_length=40)


class Encargo(Entrada):
    titulo: str = Field(min_length=3, max_length=64, pattern=r"^[^\x00-\x1f<>]+$")
    comuna: str = Field(default="", max_length=48, pattern=r"^[^\x00-\x1f<>]*$")
    plazo: int = Field(default=1, strict=True, ge=1, le=365)
    neto: int = Field(default=0, ge=0, le=10_000_000_000)
    superficie: float | None = Field(default=None, gt=0, le=100000)
    informe: bool = False
    # Lo observado en la visita, para el informe técnico. Sin nombres ni direcciones.
    notas: str = Field(default="", max_length=1200, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$")
    partidas: list[PartidaRedaccion] = Field(min_length=1, max_length=12)


class Material(Entrada):
    material: str = Field(min_length=2, max_length=70)


class Compra(Entrada):
    necesito: Decimal = Field(gt=0, le=100000)
    contenido: Decimal = Field(gt=0, le=100000)
    precio_envase: int = Field(strict=True, ge=1, le=100_000_000)
    despacho: int = Field(default=0, strict=True, ge=0, le=10_000_000)


@app.get("/salud", tags=["servicio"])
def salud():
    """Estado del servicio y modo del modelo y de los precios."""
    return {"estado": "ok", "version": VERSION, "modelo_activo": modelo.modo(),
            "precios": precios.modo()}


@app.post("/consultas", tags=["guía"])
def consultar(datos: Pregunta):
    """Responde una duda con el manual de Fix Master y cita la fuente."""
    return guia.responder(datos.pregunta)


@app.post("/desglose", tags=["guía"])
def desglosar(datos: Solicitud):
    """Propone partidas (sin precio) y preguntas pendientes para una solicitud."""
    return guia.desglosar(datos.descripcion).model_dump()


@app.get("/empresa", tags=["presupuesto"])
def ver_empresa():
    """Datos de la empresa para prellenar la cotización (sin datos bancarios)."""
    return empresa.publica()


@app.post("/armado", tags=["guía"])
def armar(datos: Trabajo):
    """Arma partidas con materiales, mano de obra, extras, preguntas y supuestos (materiales sin precio)."""
    return armado.armar(datos.descripcion, datos.superficie, datos.sistemas)


@app.post("/calculo", tags=["guía"])
def calcular_material(datos: Trabajo):
    """Cuánto material necesita una labor (cantidades con rendimiento y merma declarados), sin precios."""
    return armado.calcular_materiales(datos.descripcion, datos.superficie, datos.sistemas)


@app.post("/redaccion", tags=["presupuesto"])
def redactar(datos: Encargo):
    """Redacta la propuesta comercial por partidas: alcance, materiales, plazo, exclusiones y observaciones."""
    encargo = datos.model_dump()
    datos_empresa, _ = empresa.cargar()
    encargo.update(garantia_meses=datos_empresa.garantia_meses, vigencia_dias=datos_empresa.vigencia_dias)
    return armado.redactar(encargo)


@app.post("/precios", tags=["precios"])
def buscar_precios(datos: Material):
    """Busca un material en Chilemat, Sodimac, Easy y Construmart."""
    try:
        return precios.buscar(datos.material)
    except ValueError as e:
        if isinstance(e, EntradaRechazada):
            raise
        return error(422, "entrada_invalida", str(e))


@app.post("/compras", tags=["precios"])
def comprar(datos: Compra):
    """Envases completos y costo efectivo con despacho para una necesidad."""
    return costo_efectivo(datos.necesito, datos.contenido, datos.precio_envase, datos.despacho)


@app.post("/presupuestos", tags=["presupuesto"])
def presupuestar(obra: Obra):
    """Calcula importes, costo, recargo, neto, IVA, total y margen."""
    return calcular(obra)


@app.post("/presupuestos/pdf", tags=["presupuesto"])
def exportar(obra: Obra, tipo: Literal["interno", "comercial"] = "interno"):
    """PDF interno (con costos y respaldo) o comercial (solo alcance y totales de venta)."""
    if not obra.revisado:
        return error(409, "falta_revision", "Confirma la revisión de las partidas antes de exportar.")
    if tipo == "comercial" and not obra.cliente.nombre:
        return error(422, "falta_cliente", "Escribe el nombre del cliente antes de exportar.")
    nombre = "Cotizacion.pdf" if tipo == "comercial" else "Interno.pdf"
    return Response(pdf.generar(obra, tipo == "comercial"), media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename={nombre}"})
