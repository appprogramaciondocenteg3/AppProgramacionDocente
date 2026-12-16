"""Comprueba que los documentos del plan calcen entre sí.

Uso: python3 tools/revisar_documentos.py

Revisa el tablero de docs/HOJA-DE-RUTA.md, las fichas de docs/sesiones/, docs/PREGUNTAS.md,
los nombres de docs/progreso/ y los enlaces entre documentos. No cambia nada: lista lo que
no calza y termina con código 1 si encontró algo.
"""
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"
SIN_FILA = {"_plantilla", "HISTORIAL", "planificacion"}
ESTADOS = re.compile(r"^(Pendiente|Hecha( y revisada)? \(\d{4}-\d\d-\d\d\)|Espera decisión: .+)")
NOMBRE_PROGRESO = re.compile(r"^\d{4}-\d\d-\d\d-[A-Za-z0-9-]+\.md$")


def filas_del_tablero():
    """Devuelve {archivo de la ficha: (id, depende de, estado)}."""
    filas = {}
    texto = (DOCS / "HOJA-DE-RUTA.md").read_text(encoding="utf-8")
    for linea in texto.split("\n"):
        m = re.match(r"\| \[([^\]]+)\]\(sesiones/([^)]+)\.md\) \|", linea)
        if m:
            celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
            filas[m.group(2)] = (m.group(1), celdas[3], celdas[4])
    return filas


def revisar():
    fallas = []
    filas = filas_del_tablero()
    fichas = {p.stem: p.read_text(encoding="utf-8") for p in (DOCS / "sesiones").glob("*.md")}
    preguntas = (DOCS / "PREGUNTAS.md").read_text(encoding="utf-8")
    ids = {fila[0]: archivo for archivo, fila in filas.items()}

    for archivo in sorted(set(fichas) - set(filas) - SIN_FILA):
        fallas.append(f"docs/sesiones/{archivo}.md no tiene fila en el tablero")
    for archivo in sorted(set(filas) - set(fichas)):
        fallas.append(f"el tablero cita docs/sesiones/{archivo}.md, que no existe")

    for archivo, (ident, depende, estado) in sorted(filas.items()):
        ficha = fichas.get(archivo, "")
        if not ESTADOS.match(estado):
            fallas.append(f"{ident}: el estado «{estado}» no es uno de los del tablero")
        hecha = estado.startswith("Hecha")
        if hecha and "## Qué dejó" not in ficha:
            fallas.append(f"{ident}: está hecha y su ficha no tiene «## Qué dejó»")
        if not hecha:
            if "## Encargo" not in ficha:
                fallas.append(f"{ident}: su ficha no tiene «## Encargo»")
            if "**Depende de:**" not in ficha:
                fallas.append(f"{ident}: su ficha no tiene «Depende de»")
        for dep in [d.strip() for d in depende.split(",") if d.strip() not in ("", "—")]:
            if dep not in ids:
                fallas.append(f"{ident}: depende de «{dep}», que no está en el tablero")
            elif estado.startswith("Hecha") and not filas[ids[dep]][2].startswith("Hecha"):
                fallas.append(f"{ident}: está hecha, pero depende de {dep}, que no lo está")
        if estado.startswith("Espera decisión:"):
            for pid in re.findall(r"\b(?:[A-Z]-?\d+|MOCKUP \d)\b", estado):
                if pid not in preguntas:
                    fallas.append(f"{ident}: espera {pid}, que no está en docs/PREGUNTAS.md")

    for p in sorted((DOCS / "progreso").glob("*.md")):
        if p.name != "README.md" and not NOMBRE_PROGRESO.match(p.name):
            fallas.append(f"docs/progreso/{p.name}: el nombre no es AAAA-MM-DD-<id>.md")

    documentos = [RAIZ / "README.md", RAIZ / "CLAUDE.md", *DOCS.glob("*.md"), *DOCS.glob("*/*.md")]
    for doc in documentos:
        for m in re.finditer(r"\]\(([^)#:]+\.md)\)", doc.read_text(encoding="utf-8")):
            if not (doc.parent / m.group(1)).exists():
                fallas.append(f"{doc.relative_to(RAIZ)}: enlace roto a {m.group(1)}")
    return fallas


if __name__ == "__main__":
    encontradas = revisar()
    for falla in encontradas:
        print("-", falla)
    print(f"{len(encontradas)} cosas por corregir." if encontradas else "Tablero, fichas, preguntas y enlaces calzan.")
    sys.exit(1 if encontradas else 0)
