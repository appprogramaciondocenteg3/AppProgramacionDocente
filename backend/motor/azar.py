"""Números aleatorios repetibles del motor.

Todo número aleatorio del motor sale de ``mulberry32(semilla)``; nunca de ``random``.
Quién crea generadores y cuántos (uno por fotografía, uno por movimiento con
reubicación, uno por simulación de la verificación completa): HANDOFF §5.6.2.

Decisión de la Sesión 3 (2026-12-09): ``pfRandom_`` vive aquí y no en
``fotografia.py`` (ver specs/motor-base/SPEC.md).
"""

from __future__ import annotations

from typing import Callable

_MASCARA_32 = 0xFFFFFFFF


def _imul(x: int, y: int) -> int:
    """``Math.imul(x, y) >>> 0``: los 32 bits bajos del producto, sin signo."""
    return (x * y) & _MASCARA_32


def mulberry32(semilla: int) -> Callable[[], float]:
    """Generador con semilla (mulberry32): devuelve una función que da flotantes en [0, 1).

    Reproduce el original bit a bit con aritmética de enteros sin signo de 32 bits.
    La semilla se reduce como ``semilla >>> 0`` (las negativas y las mayores de 2³²
    dan la vuelta). Solo acepta enteros: el código antiguo siempre la recibe de la
    configuración (12345).

    Origen: PF_Todo.gs › pfRandom_
    """
    if isinstance(semilla, bool) or not isinstance(semilla, int):
        raise TypeError(f"la semilla debe ser un entero, no {type(semilla).__name__}")
    a = semilla & _MASCARA_32

    def rnd() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & _MASCARA_32
        t = a
        t = _imul(t ^ (t >> 15), t | 1)
        t ^= (t + _imul(t ^ (t >> 7), t | 61)) & _MASCARA_32
        return ((t ^ (t >> 14)) & _MASCARA_32) / 4294967296

    return rnd
