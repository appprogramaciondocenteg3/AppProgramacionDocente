"""Reconocer un RUT escrito donde no debe estar: en la pregunta a la IA (BD5) y en las hojas de alumnos (BD2)."""

from __future__ import annotations

import re
import unicodedata

_SEP = r"(?:\.\s?|[\s,'’´`·•/_])"
_SIGNO = r"\s?[.'’´`·•/_]\s?"  # los que separan miles; con coma o espacio puede ser una lista: «20, 100, 200»
_ENTRE = r"[\W_]{1,3}"
# Sin exigir que calce el dígito verificador: un RUT mal copiado también identifica a alguien.
_RUT = re.compile("|".join((
    r"\d{7,}",  # todo junto, con o sin dígito verificador
    rf"(?<!\d)(?<!\d-)\d{{1,2}}(?P<sep>{_SEP}|\s{{2,3}})\d{{3}}(?P=sep)\d{{3}}(?!\d)",  # 12.345.678
    rf"(?<!\w)(?<!\d-)\d{{1,2}}(?:{_SIGNO}\d{{3}}(?:{_SIGNO}|\s)?|\s?\d{{3}}{_SIGNO})\d{{3}}(?!\d)",  # 12 . 345 . 678, 12345.678
    rf"(?<!\d)\d{{1,2}}{_ENTRE}\d{{3}}{_ENTRE}\d{{3}}[\W_]{{0,2}}-\s{{0,2}}[\dk](?![\da-z])",  # 12  345/678 - 9
    rf"(?<!\d)\d{{1,2}}{_SEP}?\d{{3}}{_SEP}?\d{{3}}\s?-\s?[\dk](?![\da-z])",  # 12.345678-9
    r"(?<!\d)\d{1,2}-\d{3}-\d{3}(?!\d)",
)), re.IGNORECASE)


def trae_rut(texto: str) -> bool:
    """Si trae algo con forma de RUT, también con guiones largos, cifras de ancho completo o caracteres invisibles."""
    limpio = "".join("-" if unicodedata.category(c) == "Pd" or c == "\u2212" else c
                     for c in unicodedata.normalize("NFKC", texto) if unicodedata.category(c) not in ("Cf", "Mn", "Me"))
    return _RUT.search(limpio) is not None
