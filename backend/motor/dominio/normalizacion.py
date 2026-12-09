"""Normalización de textos de la planilla: paralelos, asignaturas y días (R-NOR-01 a R-NOR-03).

Reproduce las rarezas del código antiguo tal cual (B-01, B-02 y B-03) mientras Ignacio no decida
corregirlas (V-09).
"""

import re
from collections.abc import Container
from typing import Final

# Espacios que quita String.prototype.trim de JS (WhiteSpace y LineTerminator de ECMAScript). No es
# lo mismo que str.strip de Python, que no quita U+FEFF y sí quita U+001C–U+001F y U+0085.
ESPACIOS_JS: Final = (
    "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004"
    "\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
)
_EXTERNO: Final = re.compile(r"-[xX][xX]\Z")
_DOS_DIGITOS: Final = re.compile(r"[0-9]{2}")
_ESPACIOS_SEGUIDOS: Final = re.compile(f"[{ESPACIOS_JS}]+")


def texto(valor: str | int | None) -> str:
    """Celda → texto sin espacios a los lados; vacío si no hay valor.

    Origen: PF_Todo.gs › pfTexto_
    """
    return "" if valor is None else str(valor).strip(ESPACIOS_JS)


def colapsar_espacios(t: str) -> str:
    """Cada tramo de espacios (los de ``\\s`` en JS) pasa a ser un espacio, como ``t.replace(/\\s+/g, " ")``."""
    return _ESPACIOS_SEGUIDOS.sub(" ", t)


def normalizar_dia(dia: str | None) -> str:
    """«Lunes» → «Lu»: con 3 o más caracteres se quedan los 2 primeros.

    Origen: PF_Todo.gs › pfNormalizarDia_
    """
    crudo = texto(dia)
    return crudo[:2] if len(crudo) >= 3 else crudo


def normalizar_paralelo(materia: str | int | None) -> str | None:
    """«ICI1241-1» → «ICI1241-01»; «FIN100-14-6» → «FIN100-14-06». ``None`` si no parece paralelo.

    R-NOR-01. Rareza B-03: «MAT1002-X» da «MAT1002-0X».

    Origen: PF_Todo.gs › pfNormalizarParalelo_
    """
    crudo = texto(materia)
    if not crudo or len(crudo) <= 6 or crudo == "CLAVE PROTEGIDA":
        return None
    if "-" not in crudo:
        return crudo[:-2] + "-" + crudo[-2:]
    partes = crudo.split("-")
    if len(partes) > 2:
        partes = ["-".join(partes[:-1]), partes[-1]]
    asignatura = texto(partes[0])
    numero = texto(partes[1])
    if not asignatura:
        return crudo
    if not numero:
        return asignatura
    return asignatura + "-" + (numero if len(numero) >= 2 else "0" + numero)


def asignatura_de_paralelo(id_paralelo: str | None) -> str:
    """La asignatura de un paralelo: el id sin sus 3 últimos caracteres.

    R-NOR-03. Rareza B-02: «IER010-100» da «IER010-».

    Origen: PF_Todo.gs › pfCursoDesdeParalelo_
    """
    return id_paralelo[:-3] if id_paralelo else ""


def es_externo(id_paralelo: str | int | None) -> bool:
    """Paralelo de servicio («-XX»): cuenta para choques y ventanas, pero no se sugiere moverlo.

    Origen: PF_Todo.gs › pfEsExterno_
    """
    return _EXTERNO.search(texto(id_paralelo)) is not None


def normalizar_asignatura(materia: str | None, asignaturas: Container[str] | None, corregir: bool) -> str:
    """Sigla de un token de PREDICCION → sigla del catálogo.

    R-NOR-02. Con ``corregir=False`` (lo vigente) reproduce B-01: «FIN100-14» se corta en «FIN100».
    Con ``corregir=True`` una sigla que ya existe en el catálogo se respeta tal cual.

    Origen: PF_Todo.gs › pfNormalizarCurso_
    """
    crudo = texto(materia)
    if not crudo:
        return ""
    if corregir and asignaturas is not None and crudo in asignaturas:
        return crudo
    if "-" in crudo:
        return texto(crudo.split("-")[0])
    if len(crudo) <= 7:
        return crudo
    if len(crudo) >= 3 and _DOS_DIGITOS.fullmatch(crudo[-2:]):
        return texto(crudo[:-2])
    return crudo
