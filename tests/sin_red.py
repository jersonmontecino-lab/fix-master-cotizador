"""Complemento de pytest que impide cualquier conexión fuera de este equipo.

Uso: python -m pytest -p tests.sin_red
"""
import socket

_conectar = socket.socket.connect


def _solo_local(self, direccion):
    host = direccion[0] if isinstance(direccion, tuple) else str(direccion)
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise OSError(f"Las pruebas no pueden conectarse a {host}")
    return _conectar(self, direccion)


socket.socket.connect = _solo_local
