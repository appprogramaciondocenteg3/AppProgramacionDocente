"""Aritmética de JS que cambia resultados en las métricas: ``Math.pow``, ``Math.max``, ``/``.

SPEC metricas, «Diferencias JS/Python». ``numero_js`` (formato.py) es ``Number()``.
"""

from __future__ import annotations

import math
import numbers

from motor.formato import numero_js

def _es_numero(x: object) -> bool:
    return isinstance(x, numbers.Real) and not isinstance(x, bool)


def _numero(x: object) -> float | int:
    """ToNumber de los operadores de JS (``-``, ``*``, ``/``).

    Un ``int`` de hasta 2⁵³ queda como ``int`` (exacto en un double); uno mayor, como el
    double de JS.
    """
    if _es_numero(x) and not (isinstance(x, numbers.Integral) and abs(int(x)) > 2**53):
        return x  # type: ignore[return-value]
    return numero_js(x)


def _cuadrado(x: float) -> float:
    """``Math.pow(x, 2)``: V8 (fdlibm) devuelve ``x * x`` con exponente 2.

    En double, como JS: con un ``int`` de Python, ``x * x`` sería exacto y pasado 2⁵³
    daría otra cifra (revisión de la Sesión 6, H2: ``penalizar_ventana(10**9, 1)``).
    """
    x = float(x)
    return x * x


def pow_js(x: float, y: float) -> float:
    """``Math.pow(x, y)`` con los casos especiales de JS.

    Python difiere de JS en ``1 ** NaN`` y ``(±1) ** ±∞`` (JS: NaN), ``0 ** negativo``
    (JS: ±∞, Python lanza), base negativa con exponente no entero (JS: NaN, Python lanza)
    y desborde (JS: ±∞, Python lanza). Con exponente 1 o 2 el resultado es exacto. Con
    otro exponente puede diferir en 1 ulp de V8 (libm distinta; SPEC metricas, «Math.pow»).
    """
    x, y = float(x), float(y)
    if math.isnan(y):
        return math.nan
    if y == 0:
        return 1.0
    if math.isnan(x) or (abs(x) == 1 and math.isinf(y)):
        return math.nan
    if y == 1:
        return x
    if y == 2:
        return _cuadrado(x)
    impar = y.is_integer() and math.fmod(y, 2) != 0
    try:
        return math.pow(x, y)
    except OverflowError:
        return -math.inf if x < 0 and impar else math.inf
    except ValueError:
        if x == 0:  # 0 ** negativo
            return -math.inf if math.copysign(1, x) < 0 and impar else math.inf
        return math.nan  # base negativa, exponente no entero


def _max_js(a: float, b: float) -> float:
    """``Math.max(a, b)``: con un NaN da NaN (``max`` de Python depende del orden).

    No distingue los ceros: ``_max_js(-0.0, 0.0)`` da ``-0.0`` y JS da ``+0``. Hoy
    inalcanzable: los dos usos (``pfRazones_``) comparan con ``1e-6``. Quien lo use con
    dos valores que puedan ser ceros debe tratar ese caso.
    """
    if math.isnan(a) or math.isnan(b):
        return math.nan
    return a if a >= b else b


def _dividir(a: float, b: float) -> float:
    """``a / b`` de JS (división por 0 → ±∞ o NaN; Python lanzaría)."""
    a, b = float(a), float(b)
    if b == 0:
        if a == 0 or math.isnan(a):
            return math.nan
        return math.copysign(math.inf, a) * math.copysign(1, b)
    return a / b
