"""Números aleatorios repetibles del motor.

Todo número aleatorio del motor sale de ``mulberry32(semilla)``; nunca de ``random``.
Quién crea generadores y cuántos (uno por fotografía, uno por movimiento con
reubicación, uno por simulación de la verificación completa): HANDOFF §5.6.2.

Decisión de la Sesión 3 (2026-12-09): ``pfRandom_`` vive aquí y no en
``fotografia.py`` (ver specs/motor-base/SPEC.md).
"""

from __future__ import annotations

import math
from collections.abc import MutableSequence
from typing import Callable, TypeVar

from motor.formato import numero_js

_MASCARA_32 = 0xFFFFFFFF
T = TypeVar("T")


def _imul(x: int, y: int) -> int:
    """``Math.imul(x, y) >>> 0``: los 32 bits bajos del producto, sin signo."""
    return (x * y) & _MASCARA_32


def _a_uint32(x: object) -> int:
    """``x >>> 0`` de JS (ToUint32): Number(x), sin decimales hacia 0, módulo 2³².

    NaN, ±Infinity, None y el texto no numérico dan 0. Los enteros mayores que 2^53
    primero se redondean a flotante, como en JS.
    """
    n = numero_js(x)
    if not math.isfinite(n):
        return 0
    return math.trunc(n) & _MASCARA_32


def mulberry32(semilla: object) -> Callable[[], float]:
    """Generador con semilla (mulberry32): devuelve una función que da flotantes en [0, 1).

    Reproduce el original bit a bit con aritmética de enteros sin signo de 32 bits.
    La semilla se reduce como ``semilla >>> 0``: las negativas y las mayores de 2³²
    dan la vuelta, 12345.0 vale 12345 y "12345" también (una configuración leída
    de JSON o XLSX no hace caer el motor).

    Origen: PF_Todo.gs › pfRandom_
    """
    a = _a_uint32(semilla)

    def rnd() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & _MASCARA_32
        t = a
        t = _imul(t ^ (t >> 15), t | 1)
        t ^= (t + _imul(t ^ (t >> 7), t | 61)) & _MASCARA_32
        return ((t ^ (t >> 14)) & _MASCARA_32) / 4294967296

    return rnd


def barajar(lista: MutableSequence[T], rnd: Callable[[], float]) -> MutableSequence[T]:
    """Baraja ``lista`` en el sitio (Fisher-Yates desde el final) y la devuelve.

    Usa ``floor(rnd() * (i + 1))``, como el original: con el mismo generador da la
    misma permutación. Decisión de la Sesión 5: vive aquí y no en el catálogo
    (specs/catalogo-grilla/SPEC.md).

    Origen: PF_Todo.gs › pfBarajar_
    """
    for i in range(len(lista) - 1, 0, -1):
        j = math.floor(rnd() * (i + 1))
        lista[i], lista[j] = lista[j], lista[i]
    return lista
