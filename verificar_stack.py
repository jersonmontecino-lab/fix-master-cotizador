"""Levanta la composición, la prueba y la baja (STK-1 a STK-7).

Usa el modelo y las tiendas simulados y nunca pasa una clave a los contenedores.
Los puertos se leen de PUERTO_API y PUERTO_INTERFAZ (8000 y 8080 por defecto).
"""
import json
import os
import subprocess
import sys

from comprobaciones import RAIZ, informar
from ensayo_demo import OBRA, pedir

API = int(os.getenv("PUERTO_API", "8000"))
INTERFAZ = int(os.getenv("PUERTO_INTERFAZ", "8080"))


def entorno_docker():
    entorno = dict(os.environ)
    entorno.update(MODELO="simulado", PRECIOS="simulado", ANTHROPIC_API_KEY="",
                   PUERTO_API=str(API), PUERTO_INTERFAZ=str(INTERFAZ))
    return entorno


def compose(*args, tope=600):
    return subprocess.run(["docker", "compose", *args], cwd=RAIZ, capture_output=True, text=True,
                          errors="replace", timeout=tope, env=entorno_docker())


def ultima(r):
    lineas = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    return lineas[-1][:150] if lineas else ""


def contenedores():
    r = compose("ps", "-a", "--format", "json")
    texto = r.stdout.strip()
    if not texto:
        return []
    return json.loads(texto) if texto.startswith("[") else [json.loads(l) for l in texto.splitlines()]


def casos():
    tabla = [
        ("consulta con fuente", "POST", "/api/consultas", {"pregunta": "¿Cómo se paga el trabajo?"}, 200, "condiciones.txt"),
        ("presupuesto", "POST", "/api/presupuestos", OBRA, 200, '"total":1613640'),
        ("PDF sin revisión", "POST", "/api/presupuestos/pdf", {**OBRA, "revisado": False}, 409, "falta_revision"),
        ("desglose", "POST", "/api/desglose", {"descripcion": "Pintar muro con fisuras"}, 200, "Pintura de muros"),
        ("ruta desconocida", "GET", "/api/otra", None, 404, "no_encontrado"),
    ]
    fallas = []
    for nombre, metodo, ruta, cuerpo, estado, contiene in tabla:
        obtenido, texto, _ = pedir(INTERFAZ, metodo, ruta, cuerpo, tope=40)
        if obtenido != estado or contiene not in texto:
            fallas.append(f"{nombre} ({obtenido})")
    return not fallas, f"fallan: {fallas}" if fallas else f"{len(tabla)} de {len(tabla)} casos por la interfaz"


def main():
    resultados = []
    configuracion = compose("config", "--quiet", tope=60)
    resultados.append(("STK-1", "compose.yaml válido", configuracion.returncode == 0, ultima(configuracion)))
    try:
        arriba = compose("up", "-d", "--build", "--wait", "--wait-timeout", "120")
        resultados.append(("STK-2", "los servicios arrancan", arriba.returncode == 0,
                           "" if arriba.returncode == 0 else ultima(arriba)))
        estados = {c.get("Service"): c.get("Health") or c.get("State") for c in contenedores()}
        sanos = estados and all(v == "healthy" for v in estados.values()) and set(estados) == {"api", "interfaz"}
        resultados.append(("STK-3", "todos sanos", bool(sanos), str(estados)))
        estado, texto, _ = pedir(API, "GET", "/salud")
        resultados.append(("STK-4", "la API responde", estado == 200 and '"modelo_activo":"simulado"' in texto,
                           f"{API}/salud → {estado}"))
        estado, texto, _ = pedir(INTERFAZ, "GET", "/api/salud")
        pagina, html, _ = pedir(INTERFAZ, "GET", "/")
        resultados.append(("STK-5", "la interfaz llega a la API", estado == 200 and pagina == 200 and "<html" in html.lower(),
                           f"{INTERFAZ}/api/salud → {estado}, página → {pagina}"))
        resultados.append(("STK-6", "tabla de casos pasa", *casos()))
    finally:
        abajo = compose("down", "--remove-orphans", tope=180)
        restos = contenedores()
        redes = subprocess.run(["docker", "network", "ls", "--filter", f"name={RAIZ.name}", "-q"],
                               capture_output=True, text=True).stdout.split()
    resultados.append(("STK-7", "se apaga sin dejar restos", abajo.returncode == 0 and not restos and not redes,
                       f"{len(restos)} contenedores y {len(redes)} redes quedan"))
    return informar(resultados)


if __name__ == "__main__":
    sys.exit(main())
