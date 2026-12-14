"""Cálculo del presupuesto en pesos chilenos enteros. No depende del servidor."""
from decimal import Decimal, ROUND_HALF_UP
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

UNIDADES = Literal["día", "m²", "ml", "unidad", "global", "m³", "kg", "litro", "rollo", "tineta",
                   "saco", "plancha", "caja", "viaje", "punto"]
TEXTO = r"^[^\x00-\x1f<>]+$"
MAXIMO_PARTIDAS = 60


class Datos(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Cliente(Datos):
    nombre: str = Field(default="", max_length=70, pattern=r"^[^\x00-\x1f<>]*$")
    comuna: str = Field(default="", max_length=48, pattern=r"^[^\x00-\x1f<>]*$")


class Partida(Datos):
    nombre: str = Field(min_length=1, max_length=54, pattern=TEXTO)
    cantidad: Decimal = Field(gt=0, le=100000, decimal_places=2)
    unidad: UNIDADES
    precio: int = Field(strict=True, ge=1, le=100_000_000)
    tipo: Literal["mano de obra", "material", "equipo", "gasto", "transporte", "retiro", "traslado",
                  "otro"] = "otro"
    # Partida de la propuesta a la que pertenece el ítem («Pintura de muros»).
    grupo: str = Field(default="", max_length=54, pattern=r"^[^\x00-\x1f<>]*$")
    # Respaldo del precio (proveedor, fecha, formato, referencia). Solo va al PDF interno.
    fuente: str = Field(default="", max_length=200, pattern=r"^[^\x00-\x1f<>]*$")


LINEA = r"^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]*$"


class Alcance(Datos):
    partida: str = Field(min_length=1, max_length=54, pattern=LINEA)
    pasos: list[Annotated[str, Field(min_length=1, max_length=240, pattern=LINEA)]] = Field(min_length=1, max_length=10)


Frase = Annotated[str, Field(min_length=1, max_length=300, pattern=LINEA)]
Parrafo = Annotated[str, Field(min_length=1, max_length=900, pattern=LINEA)]


class Informe(Datos):
    """Informe técnico de evaluación: lo constatado en la visita y la conclusión técnica."""
    texto: list[Parrafo] = Field(min_length=1, max_length=5)
    conclusion: str = Field(default="", max_length=900, pattern=LINEA)


class Etapa(Datos):
    etapa: str = Field(min_length=1, max_length=30, pattern=LINEA)
    porcentaje: int = Field(strict=True, ge=1, le=100)
    momento: str = Field(min_length=1, max_length=160, pattern=LINEA)


class Propuesta(Datos):
    """Texto de la cotización con la estructura de Fix Master, revisado por el encargado."""
    informe: Informe | None = None
    alcance: list[Alcance] = Field(default_factory=list, max_length=12)
    condiciones: list[Frase] = Field(default_factory=list, max_length=12)
    plazo: str = Field(default="", max_length=400, pattern=LINEA)
    garantia: str = Field(default="", max_length=400, pattern=LINEA)
    exclusiones_garantia: list[Frase] = Field(default_factory=list, max_length=8)
    pago: list[Etapa] = Field(default_factory=list, max_length=4)
    vigencia: str = Field(default="", max_length=120, pattern=LINEA)
    valor_por_partida: bool = Field(default=False, strict=True)

    @model_validator(mode="after")
    def pago_completo(self):
        if self.pago and sum(e.porcentaje for e in self.pago) != 100:
            raise ValueError("las etapas de pago deben sumar 100 %")
        return self


class Obra(Datos):
    cliente: Cliente = Field(default_factory=Cliente)
    codigo: str = Field(default="", max_length=16, pattern=r"^(?:[A-Z]{2,3}-\d{4}-\d{1,5})?$")
    titulo: str = Field(min_length=3, max_length=64, pattern=TEXTO)
    partidas: list[Partida] = Field(min_length=1, max_length=MAXIMO_PARTIDAS)
    recargo: Decimal = Field(ge=0, le=100, decimal_places=2)
    iva: Decimal = Field(ge=0, le=100, decimal_places=2)
    plazo: int = Field(strict=True, ge=1, le=365)
    condiciones: str = Field(min_length=3, max_length=400, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f<>]+$")
    revisado: bool = Field(default=False, strict=True)
    # Quién ejecuta: aparece en el encabezado de la cotización, como en las de Fix Master.
    maestro: str = Field(default="", max_length=40, pattern=r"^[^\x00-\x1f<>]*$")
    ayudantes: str = Field(default="", max_length=40, pattern=r"^[^\x00-\x1f<>]*$")
    propuesta: Propuesta | None = None


def pesos(valor):
    """Redondeo comercial a peso entero: 0,5 sube."""
    return int(Decimal(valor).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calcular(obra):
    """Importes por partida, costo, recargo sobre costo, neto, IVA, total y margen."""
    importes = [pesos(p.cantidad * p.precio) for p in obra.partidas]
    costo = sum(importes)
    recargo = pesos(costo * obra.recargo / 100)
    neto = costo + recargo
    impuesto = pesos(neto * obra.iva / 100)
    margen = round(100 * recargo / neto, 2) if neto else 0.0
    return {"importes": importes, "costo": costo, "recargo": recargo, "neto": neto,
            "impuesto": impuesto, "total": neto + impuesto, "margen": margen,
            "abono": pesos(Decimal(neto + impuesto) / 2)}


def envases(necesito, contenido):
    """Envases completos para cubrir una necesidad: 26 kg en sacos de 25 kg son 2."""
    necesito, contenido = Decimal(str(necesito)), Decimal(str(contenido))
    if necesito <= 0 or contenido <= 0:
        raise ValueError("La necesidad y el contenido deben ser mayores que cero.")
    return int((necesito / contenido).to_integral_value(rounding="ROUND_CEILING"))


def costo_efectivo(necesito, contenido, precio_envase, despacho=0):
    """Lo que se paga de verdad por la cantidad necesaria, con despacho."""
    n = envases(necesito, contenido)
    return {"envases": n, "compra": n * precio_envase, "despacho": despacho,
            "total": n * precio_envase + despacho}


def neto_desde_publicado(precio, iva=19, incluye_iva=True):
    """Precio publicado en tienda (normalmente con IVA) a base neta, sin sumar IVA dos veces."""
    return pesos(Decimal(precio) * 100 / (100 + Decimal(iva))) if incluye_iva else int(precio)
