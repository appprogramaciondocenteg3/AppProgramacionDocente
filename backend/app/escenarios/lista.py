"""El resumen de un escenario para la lista, sin leer su archivo entero (Sesión BD6).

Un archivo pesa entre 1,6 y 15 MB. ``Escenario.a_json`` escribe al comienzo todo lo que la lista necesita.
Uno guardado antes de esta sesión tiene ``prediccion`` más adelante y se lee entero. specs/escenarios-lista/SPEC.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.escenarios.modelo import LEGIBLES, Escenario

LARGO = 512  # bytes del comienzo; lo que se busca ocupa unos 200
_COMIENZO = re.compile(rb'\{"formato":(\d{1,9}),"id":"([0-9a-f]{32})","version":(\d{1,18}),"creado":"([^"\\]*)",'
                       rb'"actualizado":"([^"\\]*)","prediccion":(null|\{)')


@dataclass(frozen=True)
class Resumen:
    id: str
    version: int
    creado: str
    actualizado: str
    con_prediccion: bool


def del_comienzo(comienzo: bytes) -> Resumen | None:
    """``None`` si no tiene la forma que escribe ``a_json``: hay que leerlo entero."""
    m = _COMIENZO.match(comienzo)
    if m is None or int(m[1]) not in LEGIBLES:
        return None
    return Resumen(m[2].decode(), int(m[3]), m[4].decode("utf-8", "replace"), m[5].decode("utf-8", "replace"),
                   m[6] != b"null")


def del_archivo(contenido: bytes) -> Resumen:
    """``ValueError`` si no es un escenario que se pueda abrir."""
    e = Escenario.de_json(contenido.decode("utf-8"))
    if not all(isinstance(x, str) for x in (e.id, e.creado, e.actualizado)):
        raise ValueError("el escenario no tiene los campos esperados")
    return Resumen(e.id, e.version, e.creado, e.actualizado, e.prediccion is not None)
