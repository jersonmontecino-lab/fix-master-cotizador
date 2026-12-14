"""Busca credenciales en el repositorio y en lo que entra a la imagen (SEC-1 a SEC-5).

Nunca abre .env ni .env.*: solo comprueba que git los ignore. Revisa los archivos que
git subiría (versionados y nuevos no ignorados) y .env.example.
"""
import re
import subprocess
import sys

from comprobaciones import RAIZ, informar, leer

PATRONES = {
    "clave de Anthropic": r"sk-ant-[A-Za-z0-9_-]{16,}",
    "clave tipo sk-": r"\bsk-[A-Za-z0-9]{32,}",
    "clave de Google": r"AIza[0-9A-Za-z_-]{35}",
    "clave de AWS": r"AKIA[0-9A-Z]{16}",
    "token de GitHub": r"gh[pousr]_[A-Za-z0-9]{30,}",
    "clave privada": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "asignación con valor": r"(?i)\b(?:api_?key|secret|password|token)\s*[=:]\s*['\"][^'\"\s]{12,}['\"]",
}
BINARIOS = {".png", ".jpg", ".jpeg", ".pdf", ".pptx", ".ico", ".woff", ".woff2"}


def git(*args):
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, errors="replace")


def archivos_del_repositorio():
    lista = git("ls-files", "-co", "--exclude-standard").stdout.split("\n")
    salida = []
    for nombre in filter(None, lista):
        base = nombre.rsplit("/", 1)[-1]
        if base.startswith(".env") and base != ".env.example":
            continue  # nunca se abre un .env
        if "." + base.rsplit(".", 1)[-1].lower() in BINARIOS:
            continue
        salida.append(nombre)
    return salida


def hallazgos(nombres):
    encontrados = []
    for nombre in nombres:
        texto = (RAIZ / nombre).read_text(encoding="utf-8", errors="ignore")
        for tipo, patron in PATRONES.items():
            for m in re.finditer(patron, texto):
                linea = texto.count("\n", 0, m.start()) + 1
                encontrados.append(f"{nombre}:{linea} ({tipo})")
    return encontrados


def sec1():
    nombres = archivos_del_repositorio()
    encontrados = hallazgos(nombres)
    return not encontrados, "; ".join(encontrados[:5]) or f"{len(nombres)} archivos revisados"


def sec2():
    ignorado = git("check-ignore", "-q", ".env").returncode == 0
    return ignorado, ".env está en .gitignore" if ignorado else ".env no está ignorado"


def sec3():
    versionado = git("ls-files", "--", ".env").stdout.strip()
    historia = git("log", "--all", "--oneline", "--", ".env").stdout.strip()
    ok = not versionado and not historia
    return ok, "nunca se versionó" if ok else "aparece en git: quítalo y cambia la clave"


def sec4():
    texto = leer(".env.example")
    con_valor = [l.split("=")[0] for l in texto.splitlines()
                 if re.match(r"\s*[A-Z_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z_]*\s*=\s*\S", l)]
    return bool(texto) and not con_valor, f"con valor: {con_valor}" if con_valor else "las claves van vacías"


def sec5():
    ignora = leer(".dockerignore")
    dockerfile = leer("Dockerfile")
    copia_todo = re.search(r"^\s*(?:COPY|ADD)\s+\.\s", dockerfile, re.M | re.I)
    copia_env = re.search(r"^\s*(?:COPY|ADD)\s+\S*\.env", dockerfile, re.M | re.I)
    env_secreto = re.search(r"^\s*(?:ENV|ARG)\s+\S*(?:KEY|TOKEN|SECRET|PASSWORD)", dockerfile, re.M | re.I)
    excluye = ".env" in ignora
    ok = excluye and not copia_todo and not copia_env and not env_secreto
    return ok, "la imagen no recibe .env ni claves" if ok else "revisa COPY, ENV y .dockerignore"


def main():
    return informar([(c, n, *f()) for c, n, f in [
        ("SEC-1", "archivos sin secretos", sec1),
        ("SEC-2", ".env ignorado por git", sec2),
        ("SEC-3", ".env fuera del repositorio", sec3),
        ("SEC-4", ".env.example sin secretos", sec4),
        ("SEC-5", "imagen sin secretos", sec5),
    ]])


if __name__ == "__main__":
    sys.exit(main())
