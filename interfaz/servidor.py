"""Servidor de la interfaz: entrega la página y reenvía /api/* a la API.

En Docker la API se alcanza por el nombre de su servicio (API_INTERNA=http://api:8000);
en el equipo, por http://127.0.0.1:8000. El navegador solo habla con este servidor.
    python -m uvicorn interfaz.servidor:app --port 8080
"""
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response

CARPETA = Path(__file__).resolve().parent
API = os.getenv("API_INTERNA", "http://127.0.0.1:8000").rstrip("/")
RUTAS = {"salud", "empresa", "consultas", "desglose", "armado", "calculo", "redaccion", "precios", "compras", "presupuestos",
         "presupuestos/pdf"}

app = FastAPI(title="Fix Master Cotizador · interfaz", docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/")
def inicio():
    return FileResponse(CARPETA / "inicio.html", headers={"Cache-Control": "no-store"})


@app.get("/marca.png")
def marca():
    return FileResponse(CARPETA / "marca.png")


@app.get("/fuentes/{nombre}")
def fuente(nombre: str):
    """Montserrat (licencia SIL OFL), la tipografía de la marca Fix Master."""
    if nombre not in {"montserrat-400.woff2", "montserrat-700.woff2", "montserrat-900.woff2"}:
        return JSONResponse({"codigo": "no_encontrado", "mensaje": "No existe ese recurso."}, 404)
    return FileResponse(CARPETA / "fuentes" / nombre, media_type="font/woff2",
                        headers={"Cache-Control": "max-age=86400"})


@app.api_route("/api/{ruta:path}", methods=["GET", "POST"])
async def reenviar(ruta: str, request: Request):
    if ruta not in RUTAS:
        return JSONResponse({"codigo": "no_encontrado", "mensaje": "No existe ese recurso."}, 404)
    cuerpo = await request.body()
    try:
        async with httpx.AsyncClient(timeout=40) as cliente:
            r = await cliente.request(request.method, f"{API}/{ruta}", content=cuerpo,
                                      params=dict(request.query_params),
                                      headers={"Content-Type": "application/json"})
    except httpx.HTTPError:
        return JSONResponse({"codigo": "api_no_disponible",
                             "mensaje": "La API no responde. Revisa que esté en marcha."}, 502)
    cabeceras = {k: v for k, v in r.headers.items()
                 if k.lower() in ("content-type", "content-disposition", "x-consulta")}
    return Response(r.content, status_code=r.status_code, headers=cabeceras)
