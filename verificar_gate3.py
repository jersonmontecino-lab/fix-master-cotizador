"""Verificador del Gate 3: corre cada comprobación del proyecto y calcula el puntaje.

Uso:
    python verificar_gate3.py                      sin Docker (resultado PROVISIONAL)
    python verificar_gate3.py --con-docker         levanta y baja la composición
    python verificar_gate3.py --con-docker --escribir   además escribe docs/gate3.md
Sale con 0 si APRUEBA, 2 si es PROVISIONAL y 1 si NO APRUEBA o faltan entregables.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from rubrica_gate3 import CRITERIOS, ENTREGABLES, NO_COMPENSABLES, UMBRAL

RAIZ = Path(__file__).resolve().parent
INFORME = RAIZ / "docs" / "gate3.md"
TOPE = 300
PY = sys.executable
PRUEBAS_IA = ["tests/parciales/test_cadena.py", "tests/parciales/test_fundamentacion.py",
              "tests/parciales/test_modelo.py", "tests/parciales/test_respaldo.py",
              "tests/parciales/test_recuperar.py", "tests/parciales/test_prompt.py"]

FUENTES = {
    "ficha": ([PY, "verificar_ficha_completa.py"], False),
    "decisiones": ([PY, "verificar_decisiones.py"], False),
    "frio": ([PY, "probar_en_frio.py"], False),
    "demo": ([PY, "ensayo_demo.py"], False),
    "respaldo": ([PY, "ensayo_demo.py", "--comprobar"], False),
    "mitigaciones": ([PY, "verificar_mitigaciones.py"], False),
    "ia": ([PY, "-m", "pytest", "-q", *PRUEBAS_IA], False),
    "servicio": ([PY, "verificar_servicio.py"], False),
    "api_md": ([PY, "generar_api_md.py", "--comprobar"], False),
    "dockerfile": ([PY, "verificar_dockerfile.py"], False),
    "compose": ([PY, "verificar_entrega.py"], False),
    "pytest": ([PY, "-m", "pytest", "-q"], False),
    "matriz": ([PY, "verificar_matriz.py"], False),
    "parciales": ([PY, "verificar_parciales.py"], False),
    "riesgos": ([PY, "verificar_riesgos.py"], False),
    "secretos": ([PY, "buscar_secretos.py"], False),
    "readme": ([PY, "verificar_readme.py"], False),
    "transferencia": ([PY, "verificar_transferencia.py"], False),
    "guion": ([PY, "medir_guion.py"], False),
    "stack": ([PY, "verificar_stack.py"], True),
    "ejecucion": ([PY, "verificar_ejecucion.py"], True),
    "registro": ([PY, "verificar_registro.py"], True),
}

LIMITES_DEL_INFORME = [
    "No demuestra que la demostración funcione en vivo frente al evaluador (NC-3).",
    "No demuestra que otra persona haya instalado el proyecto siguiendo solo el README (LIM-06).",
    "No mide la calidad de las respuestas del modelo real: la verificación usa el modelo simulado (LIM-07).",
    "No garantiza que las tiendas sigan publicando sus precios igual mañana (LIM-03).",
    "La búsqueda de secretos solo reconoce los patrones que conoce.",
]


def cifras_de_pytest(texto):
    pasan = sum(int(n) for n in re.findall(r"(\d+) passed", texto))
    fallan = sum(int(n) for n in re.findall(r"(\d+) (?:failed|error)", texto))
    return (pasan, pasan + fallan) if pasan + fallan else None


def leer_cifras(texto, codigo):
    """Fracción cumplida de una fuente a partir de su salida y su código de salida."""
    cifras = None
    hallados = re.findall(r"(\d+) de (\d+) (?:comprobaciones|reglas|pasos)", texto)
    if hallados:
        cifras = tuple(int(x) for x in hallados[-1])
    elif cifras_de_pytest(texto):
        cifras = cifras_de_pytest(texto)
    if cifras is None or cifras[1] == 0:
        return 1.0 if codigo == 0 else 0.0
    cumplidas, total = cifras
    if codigo != 0 and cumplidas == total:
        cumplidas -= 1
    return max(cumplidas, 0) / total


def primera_causa(texto):
    for linea in texto.splitlines():
        if re.match(r"\s*(FALLA|FAILED|ERROR|LIMITE|No )", linea):
            return linea.strip()[:160]
    lineas = [l for l in texto.strip().splitlines() if l.strip()]
    return lineas[-1][:160] if lineas else ""


def correr_fuente(nombre):
    orden, _ = FUENTES[nombre]
    entorno = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    inicio = time.perf_counter()
    try:
        r = subprocess.run(orden, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=TOPE, env=entorno)
        texto, codigo = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired:
        texto, codigo = f"No terminó en {TOPE} s", 1
    except OSError as e:
        texto, codigo = f"No se pudo ejecutar: {e}", 1
    fraccion = leer_cifras(texto, codigo)
    return {"fuente": nombre, "codigo": codigo, "fraccion": fraccion, "segundos": time.perf_counter() - inicio,
            "causa": "" if fraccion == 1 and codigo == 0 else primera_causa(texto)}


def puntuar(resultados):
    filas = []
    for c in CRITERIOS:
        presentes = [resultados[f]["fraccion"] for f in c["fuentes"] if f in resultados]
        puntos = c["peso"] * sum(presentes) / len(presentes) if presentes else 0.0
        filas.append({**c, "puntos": puntos, "evidencia": len(presentes)})
    return filas


def no_compensables_que_fallan(resultados):
    return [nc["id"] for nc in NO_COMPENSABLES
            if any(f in resultados and (resultados[f]["fraccion"] < 1 or resultados[f]["codigo"] != 0)
                   for f in nc["fuentes"])]


def decidir(puntaje, fallan, omitidas):
    if fallan or puntaje < UMBRAL:
        return "NO APRUEBA"
    if omitidas:
        return "PROVISIONAL"
    return "APRUEBA"


def nota(puntaje):
    if puntaje < UMBRAL:
        return 1 + 3 * puntaje / UMBRAL
    return 4 + 3 * (puntaje - UMBRAL) / (100 - UMBRAL)


def confirma_el_evaluador():
    return [(nc["id"], nc["evaluador"]) for nc in NO_COMPENSABLES if nc.get("evaluador")]


def entregables_que_faltan():
    return [(grupo, a) for grupo, archivos in ENTREGABLES for a in archivos if not (RAIZ / a).exists()]


def huella_del_repositorio():
    r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, capture_output=True, text=True)
    commit = r.stdout.strip() or "sin commit"
    sucio = subprocess.run(["git", "status", "--porcelain"], cwd=RAIZ, capture_output=True, text=True).stdout
    return commit + (" con cambios sin commit" if sucio.strip() else "")


def informe(resultados, filas, puntaje, resultado, modo, omitidas, fallan):
    marca = lambda ok: "PASA" if ok else "FALLA"  # noqa: E731
    lineas = ["# Informe del Gate 3", "",
              f"- Fecha: {time.strftime('%Y-%m-%d %H:%M')}",
              f"- Modo: {modo}",
              f"- Huella: {huella_del_repositorio()}",
              f"- Puntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})",
              f"- Nota: {nota(puntaje):.1f}",
              f"- Resultado: {resultado}", "",
              "## Criterios", "", "| Criterio | Peso | Puntos | Fuentes |", "|---|---|---|---|"]
    for f in filas:
        detalle = ", ".join(f"{x} {resultados[x]['fraccion']:.0%}" if x in resultados else f"{x} omitida"
                            for x in f["fuentes"])
        lineas.append(f"| {f['id']} {f['nombre']} | {f['peso']} | {f['puntos']:.1f} | {detalle} |")
    lineas += ["", "## No compensables", "", "| Condición | Resultado |", "|---|---|"]
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            estado = "La confirma el evaluador"
        elif any(x in omitidas for x in nc["fuentes"]):
            estado = "Sin evidencia completa"
        else:
            estado = marca(nc["id"] not in fallan)
        lineas.append(f"| {nc['id']} {nc['nombre']} | {estado} |")
    lineas += ["", "## Lo que confirma el evaluador", ""]
    lineas += [f"- {i}: {t}" for i, t in confirma_el_evaluador()]
    lineas += ["", "## Fuentes", "", "| Fuente | Resultado | Cumplido | Primera causa |", "|---|---|---|---|"]
    for nombre in FUENTES:
        if nombre in resultados:
            r = resultados[nombre]
            ok = r["fraccion"] == 1 and r["codigo"] == 0
            lineas.append(f"| {nombre} | {marca(ok)} | {r['fraccion']:.0%} | {r['causa'].replace('|', '/')} |")
        else:
            lineas.append(f"| {nombre} | Omitida (necesita Docker) | | |")
    lineas += ["", "## Entregables", "", "| Entregable | Archivos |", "|---|---|"]
    for grupo, archivos in ENTREGABLES:
        lineas.append(f"| {grupo} | " + ", ".join(f"[{a}](../{a})" for a in archivos) + " |")
    lineas += ["", "## Lo que este informe no demuestra", ""] + [f"- {l}" for l in LIMITES_DEL_INFORME]
    return "\n".join(lineas) + "\n"


def docker(*args, tope=300):
    """La composición del Gate corre con el modelo y las tiendas simulados y sin clave."""
    entorno = {**os.environ, "MODELO": "simulado", "PRECIOS": "simulado", "ANTHROPIC_API_KEY": ""}
    return subprocess.run(["docker", "compose", *args], cwd=RAIZ, capture_output=True, text=True,
                          errors="replace", timeout=tope, env=entorno)


def bajar():
    docker("down", "--remove-orphans")


def levantar():
    r = docker("up", "-d", "--build", "--wait", "--wait-timeout", "120", tope=600)
    if r.returncode != 0:
        print(primera_causa(r.stdout + r.stderr) or "docker compose up falló")
    return r.returncode == 0


def correr_todas(con_docker):
    resultados = {}
    if con_docker:
        bajar()
    for nombre, (_, necesita_docker) in FUENTES.items():
        if necesita_docker and not con_docker:
            continue
        if nombre == "ejecucion" and not levantar():
            resultados[nombre] = {"fuente": nombre, "codigo": 1, "fraccion": 0.0, "segundos": 0,
                                  "causa": "La composición no levantó"}
            continue
        r = correr_fuente(nombre)
        resultados[nombre] = r
        estado = "PASA" if r["fraccion"] == 1 and r["codigo"] == 0 else "FALLA"
        print(f"{estado} {nombre} ({r['fraccion']:.0%}, {r['segundos']:.0f} s) {r['causa']}".rstrip())
    if con_docker:
        bajar()
    return resultados


def main(argumentos=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--con-docker", action="store_true")
    p.add_argument("--escribir", action="store_true")
    a = p.parse_args(argumentos)
    faltan = entregables_que_faltan()
    if faltan:
        for grupo, archivo in faltan:
            print(f"Falta el entregable {grupo}: {archivo}")
        return 1
    resultados = correr_todas(a.con_docker)
    omitidas = [n for n in FUENTES if n not in resultados]
    filas = puntuar(resultados)
    puntaje = sum(f["puntos"] for f in filas)
    fallan = no_compensables_que_fallan(resultados)
    resultado = decidir(puntaje, fallan, omitidas)
    modo = "con Docker" if a.con_docker else "sin Docker"
    texto = informe(resultados, filas, puntaje, resultado, modo, omitidas, fallan)
    print(f"Puntaje {puntaje:.1f} de 100 · nota {nota(puntaje):.1f} · {resultado}")
    if a.escribir:
        INFORME.write_text(texto, encoding="utf-8")
        print(f"Escribí {INFORME.relative_to(RAIZ).as_posix()}")
    return {"APRUEBA": 0, "PROVISIONAL": 2}.get(resultado, 1)


if __name__ == "__main__":
    sys.exit(main())
