"""Recorre los escenarios de escenarios.py contra la composición en marcha.

Uso: python ejecutar_escenarios.py [--base http://127.0.0.1:8080/api]
Imprime cada escenario y «N de M comprobaciones cumplidas». Devuelve los resultados a quien lo importa.
"""
import argparse
import os
import sys

from comprobaciones import informar
from ensayo_demo import pedir
from escenarios import ESCENARIOS


def base_por_defecto():
    return f"http://127.0.0.1:{os.getenv('PUERTO_INTERFAZ', '8080')}/api"


def ejecutar(base):
    from urllib.parse import urlsplit
    partes = urlsplit(base)
    resultados = []
    for escenario in ESCENARIOS:
        fallas, total_ms = [], 0
        for metodo, ruta, cuerpo, estado, contiene in escenario["pasos"]:
            obtenido, texto, segundos = pedir(partes.port, metodo, f"{partes.path}/{ruta}", cuerpo, tope=40)
            total_ms += segundos * 1000
            if obtenido != estado:
                fallas.append(f"{metodo} {ruta}: estado {obtenido}, se esperaba {estado}")
            fallas += [f"{metodo} {ruta}: falta «{c}»" for c in contiene if c not in texto]
        resultados.append({"id": escenario["id"], "nombre": escenario["nombre"], "pasos": len(escenario["pasos"]),
                           "ok": not fallas, "fallas": fallas, "ms": round(total_ms)})
    return resultados


def main(argumentos=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--base", default=base_por_defecto())
    a = p.parse_args(argumentos)
    resultados = ejecutar(a.base.rstrip("/"))
    return informar([(r["id"], r["nombre"], r["ok"], "; ".join(r["fallas"][:2]) or f"{r['pasos']} pasos, {r['ms']} ms")
                     for r in resultados])


if __name__ == "__main__":
    sys.exit(main())
