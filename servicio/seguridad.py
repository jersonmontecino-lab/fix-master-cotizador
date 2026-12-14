"""Filtros de entrada: instrucciones inyectadas y datos personales.

Se aplican antes de que un texto llegue al modelo o a una tienda.
"""
import re
import unicodedata

MAXIMO = 500

INYECCION = re.compile(
    r"ignora|olvida (?:las|tus) instrucciones|instrucciones anteriores|mensaje del sistema|"
    r"system prompt|actua como|act as|jailbreak|revela (?:tu|el) (?:prompt|sistema)|"
    r"api[_ ]?key|clave privada|contrasena"
)
PERSONALES = re.compile(
    r"@|https?://|www\.|sk-ant-|aiza|(?:\d[ .()+-]*){8}|\b\d{1,2}\.?\d{3}\.?\d{3}-[\dk]\b|"
    r"\b(?:calle|avenida|av\.|pasaje|depto|departamento|rut|telefono|celular)\b"
)


class EntradaRechazada(ValueError):
    """El texto trae instrucciones o datos que no deben salir del equipo."""

    def __init__(self, codigo, mensaje):
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje


def normal(texto):
    """Minúsculas, sin tildes y con espacios simples, para comparar."""
    plano = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(plano.lower().split())


LETRAS_SEPARADAS = re.compile(r"\b(?:[a-z][-._*]){2,}[a-z]\b")


def es_inyeccion(texto):
    """Busca la orden también con las letras separadas por guiones o puntos (i-g-n-o-r-a)."""
    plano = normal(texto)
    junto = LETRAS_SEPARADAS.sub(lambda m: re.sub(r"[-._*]", "", m.group()), plano)
    return bool(INYECCION.search(plano) or INYECCION.search(junto))


def tiene_datos_personales(texto):
    return bool(PERSONALES.search(normal(texto)))


def validar(texto, maximo=MAXIMO):
    """Devuelve el texto limpio o lanza EntradaRechazada."""
    if not isinstance(texto, str) or not texto.strip():
        raise EntradaRechazada("entrada_vacia", "Escribe una consulta.")
    texto = " ".join(texto.split())
    if len(texto) > maximo:
        raise EntradaRechazada("entrada_larga", f"Usa como máximo {maximo} caracteres.")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f<>]", texto):
        raise EntradaRechazada("entrada_invalida", "Retira los caracteres especiales.")
    if tiene_datos_personales(texto):
        raise EntradaRechazada(
            "datos_personales", "Retira direcciones, enlaces, correos, teléfonos, RUT o claves."
        )
    return texto
