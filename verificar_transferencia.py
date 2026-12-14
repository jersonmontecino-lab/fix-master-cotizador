"""Revisa el registro de transferencia (TRA-1 a TRA-6)."""
import hashlib
import re
import sys

from comprobaciones import RAIZ, filas_de_tabla, informar, leer

T = leer("docs/transferencia.md")
SECCIONES = ["meta", "quién y cómo", "recorrido", "preguntas", "arreglos", "producto", "pendiente"]


def huella_readme():
    return hashlib.sha256(leer("README.md").replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]


def seccion(nombre):
    partes = re.split(r"^## +(.+)$", T, flags=re.M)
    return next((c for t, c in zip(partes[1::2], partes[2::2]) if t.strip().lower() == nombre), "")


def t1():
    titulos = [t.strip().lower() for t in re.findall(r"^## (.+)$", T, re.M)]
    faltan = [s for s in SECCIONES if s not in titulos]
    return not faltan, f"faltan: {faltan}" if faltan else f"{len(SECCIONES)} secciones"


def t2():
    meta = re.search(r"menos de (\d+) min", seccion("meta"))
    medido = re.search(r"Tiempo medido: (\d+(?:[.,]\d+)?) min", seccion("recorrido"))
    if not meta or not medido:
        return False, "falta la meta en minutos o el tiempo medido"
    valor = float(medido.group(1).replace(",", "."))
    return valor <= int(meta.group(1)), f"{valor:g} de {meta.group(1)} min"


def t3():
    filas = filas_de_tabla(seccion("preguntas"), lambda c: re.fullmatch(r"P-\d{2}", c))
    sin_respuesta = [f[0] for f in filas if len(f) < 3 or not f[2]]
    return len(filas) >= 3 and not sin_respuesta, f"{len(filas)} preguntas con respuesta"


def t4():
    filas = filas_de_tabla(seccion("arreglos"), lambda c: re.fullmatch(r"AR-\d{2}", c))
    malos = [f[0] for f in filas
             if not any((RAIZ / a).exists() for a in re.findall(r"`([\w/.-]+\.\w+)`", " ".join(f)))
             or "aplicado" not in f[-1].lower()]
    return bool(filas) and not malos, f"{len(filas)} arreglos" + (f"; sin archivo o sin aplicar: {malos}" if malos else " aplicados")


def t5():
    producto = seccion("producto")
    ok = "README.md" in producto and "docs/" in producto
    return ok, "dice qué recibe quien continúa" if ok else "falta declarar el producto"


def t6():
    registrada = re.search(r"Huella del README: (\w+)", T)
    actual = huella_readme()
    ok = bool(registrada) and registrada.group(1) == actual
    return ok, "coincide con el README actual" if ok else f"el README cambió: repite el recorrido y anota {actual}"


def main():
    if not T:
        print("No existe docs/transferencia.md")
        return 1
    return informar([(c, n, *f()) for c, n, f in [
        ("TRA-1", "estructura", t1), ("TRA-2", "meta cumplida", t2), ("TRA-3", "preguntas", t3),
        ("TRA-4", "arreglos aplicados", t4), ("TRA-5", "producto declarado", t5),
        ("TRA-6", "registro vigente", t6)]])


if __name__ == "__main__":
    sys.exit(main())
