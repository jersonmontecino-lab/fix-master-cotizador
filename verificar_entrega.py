"""Revisa la composición y su documentación (ENT-1 a ENT-7) sin levantarla."""
import json
import re
import subprocess
import sys

from comprobaciones import RAIZ, filas_de_tabla, informar, leer

README = leer("README.md")


def configuracion():
    r = subprocess.run(["docker", "compose", "config", "--format", "json"], cwd=RAIZ, capture_output=True,
                       text=True, errors="replace", timeout=60)
    return json.loads(r.stdout) if r.returncode == 0 else None


def ent1(config):
    if config is None:
        return False, "docker compose config falló"
    servicios = config.get("services", {})
    sanos = [n for n, s in servicios.items() if s.get("healthcheck")]
    depende = servicios.get("interfaz", {}).get("depends_on", {}).get("api", {}).get("condition")
    ok = set(servicios) == {"api", "interfaz"} and len(sanos) == 2 and depende == "service_healthy"
    return ok, f"servicios {sorted(servicios)}, con salud {sorted(sanos)}, interfaz espera a api: {depende}"


def ent2():
    titulos = [t.lower() for t in re.findall(r"^## (.+)$", README, re.M)]
    faltan = [t for t in ("instalación", "configuración", "arranque", "puertos", "pruebas") if t not in titulos]
    return not faltan, f"faltan: {faltan}" if faltan else "instalación, configuración, arranque, puertos y pruebas"


def ent3():
    variables = set(re.findall(r"\$\{(\w+)", leer("compose.yaml")))
    variables |= set(re.findall(r"^(\w+)=", leer(".env.example"), re.M))
    faltan = sorted(v for v in variables if f"`{v}`" not in README)
    return not faltan, f"sin explicar: {faltan}" if faltan else f"{len(variables)} variables explicadas"


def ent4():
    citados = re.findall(r"\]\(([^)#:]+)\)", README) + re.findall(r"`(\w+\.py)`", README)
    faltan = sorted({c for c in citados if not (RAIZ / c).exists()})
    return not faltan, f"no existen: {faltan}" if faltan else f"{len(set(citados))} archivos citados existen"


def ent5(config):
    if config is None:
        return False, "sin configuración"
    publicados = [str(p.get("published")) for s in config["services"].values() for p in s.get("ports", [])]
    locales = all(p.get("host_ip") == "127.0.0.1" for s in config["services"].values() for p in s.get("ports", []))
    faltan = [p for p in publicados if p not in README]
    return locales and not faltan, f"publicados {publicados} solo en 127.0.0.1" if locales else "revisa host_ip"


def ent6():
    filas = filas_de_tabla(leer("docs/verificacion_cruzada.md"), lambda c: re.match(r"\d{4}-\d{2}-\d{2}", c))
    return bool(filas), f"{len(filas)} verificaciones registradas"


def ent7():
    texto = leer("compose.yaml")
    literal = re.search(r"(?im)^\s*\w*(?:KEY|TOKEN|SECRET|PASSWORD)\w*:\s*(?!\$\{)\S+", texto)
    return not literal, "las claves solo vienen del entorno" if not literal else literal.group()


def main():
    config = configuracion()
    return informar([
        ("ENT-1", "composición con dos servicios", *ent1(config)),
        ("ENT-2", "README con las secciones", *ent2()),
        ("ENT-3", "variables explicadas", *ent3()),
        ("ENT-4", "archivos citados existen", *ent4()),
        ("ENT-5", "puertos documentados", *ent5(config)),
        ("ENT-6", "verificación cruzada registrada", *ent6()),
        ("ENT-7", "sin secretos", *ent7()),
    ])


if __name__ == "__main__":
    sys.exit(main())
