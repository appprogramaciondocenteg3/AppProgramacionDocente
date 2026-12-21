"""Lecturas de los datos de la fotografía con las reglas de JS (bloques, ranuras, casillas, ``===``).

Origen: PF_Todo.gs › PF_Indice. Antes estaban en ``asignacion.py``; se separaron en la Sesión
Rendimiento para que la vía rápida (``enteros.py``) las use sin importar la asignación.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping
from typing import Any

from motor.constantes import TOTAL_BLOQUES
from motor.formato import numero_js
from motor.objeto_js import PROTOTIPO, clave_js, recorrer_js, verdadero


def _es_propia_o_falta(d: Mapping[str, Any], k: str, que: str) -> None:
    """Lanza ``NotImplementedError`` si ``k`` solo está en el prototipo (inalcanzable)."""
    if k not in d and k in PROTOTIPO:
        raise NotImplementedError(f"{que} {k!r}: clave de Object.prototype")


def _bloques(bloques_por_paralelo: Mapping[str, Any], p: object) -> list[Any]:
    """``bloquesPorParalelo[p] || []``, recorrido con ``length`` (``recorrer_js``).

    Un valor sin ``length`` (número, bool, dict sin ``length``) no da bloques, un texto da
    sus letras y un dict «array-like» sus índices, como en JS (revisión de la Sesión 7,
    H4; dicts con ``length``: pendiente R2-H4, cerrado el 2026-12-11).
    """
    k = clave_js(p)
    _es_propia_o_falta(bloques_por_paralelo, k, "bloques del paralelo")
    v = bloques_por_paralelo.get(k)
    return recorrer_js(v) if verdadero(v) else []


def _ranura(b: object) -> int | None:
    """Bit que el original marca para el bloque ``b`` en sus máscaras ``lo``/``hi``.

    ``b < 0 || b >= 35`` salta; ``NaN`` pasa ese filtro, cae en ``hi`` y desplaza 0:
    es el bloque 32. Un decimal se trunca en el desplazamiento (``1.5`` → 1,
    ``33.7`` → 33); ``null`` y ``-0`` → 0. Comprobado en Node.
    """
    x = numero_js(b)
    if math.isnan(x):
        return 32
    if x < 0 or x >= TOTAL_BLOQUES:
        return None
    return math.trunc(x)


def _indice_conteo(b: object) -> int | None:
    """Índice de ``counts[b]`` que JS lee con ``b >= 0 && b < 35``; ``None`` si no hay.

    Igual que ``sumar_bloques``: solo un entero escrito de forma canónica (``5``, ``5.0``
    o ``"5"``) es un índice; ``1.5``, ``NaN`` o ``"05"`` leen una propiedad que nunca es > 0.
    """
    n = b if isinstance(b, numbers.Real) and not isinstance(b, bool) else numero_js(b)
    if not (0 <= n < TOTAL_BLOQUES):
        return None
    clave = clave_js(b)
    if not clave.isascii() or not clave.isdigit() or (clave != "0" and clave.startswith("0")):
        return None
    return int(clave)


def _identicos(a: object, b: object) -> bool:
    """``a === b`` de JS para textos y números (``1 === 1.0``; ``NaN !== NaN``)."""
    numero_a = isinstance(a, numbers.Real) and not isinstance(a, bool)
    numero_b = isinstance(b, numbers.Real) and not isinstance(b, bool)
    if numero_a or numero_b:
        return numero_a and numero_b and a == b
    return type(a) is type(b) and a == b
