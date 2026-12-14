"""Datos de la empresa que firman la cotización: razón social, contacto, transferencia y firmante.

Se leen de empresa.local.json en la raíz (los datos reales, que git ignora y la imagen no
copia) o, si no existe, de servicio/empresa.ejemplo.json (datos de ejemplo versionados). EMPRESA_ARCHIVO apunta a otro archivo.
Así el repositorio y la imagen nunca llevan el RUT ni la cuenta bancaria de la empresa.
"""
import json
import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

RAIZ = Path(__file__).resolve().parent.parent
LINEA = r"^[^\x00-\x1f<>]*$"


class Empresa(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)
    razon_social: str = Field(max_length=80, pattern=LINEA)
    nombre_garantia: str = Field(max_length=80, pattern=LINEA)
    direccion: str = Field(default="", max_length=100, pattern=LINEA)
    telefonos: str = Field(default="", max_length=80, pattern=LINEA)
    rut: str = Field(default="", max_length=30, pattern=LINEA)
    banco: str = Field(default="", max_length=60, pattern=LINEA)
    tipo_cuenta: str = Field(default="", max_length=40, pattern=LINEA)
    numero_cuenta: str = Field(default="", max_length=40, pattern=LINEA)
    correo_pagos: str = Field(default="", max_length=80, pattern=LINEA)
    firmante: str = Field(max_length=60, pattern=LINEA)
    cargo: str = Field(default="", max_length=60, pattern=LINEA)
    maestro: str = Field(default="Por definir", max_length=40, pattern=LINEA)
    ayudantes: str = Field(default="A definir", max_length=40, pattern=LINEA)
    garantia_meses: int = Field(default=12, ge=0, le=120)
    vigencia_dias: int = Field(default=10, ge=1, le=90)


def archivo():
    elegido = os.getenv("EMPRESA_ARCHIVO")
    if elegido:
        return Path(elegido)
    local = RAIZ / "empresa.local.json"
    return local if local.exists() else Path(__file__).resolve().parent / "empresa.ejemplo.json"


def cargar():
    ruta = archivo()
    datos = Empresa.model_validate(json.loads(ruta.read_text(encoding="utf-8")))
    return datos, ruta.name != "empresa.ejemplo.json"


def publica():
    """Lo que la pantalla necesita para prellenar: sin datos bancarios."""
    datos, real = cargar()
    return {"razon_social": datos.razon_social, "firmante": datos.firmante, "cargo": datos.cargo,
            "maestro": datos.maestro, "ayudantes": datos.ayudantes, "garantia_meses": datos.garantia_meses,
            "vigencia_dias": datos.vigencia_dias, "datos_reales": real}
