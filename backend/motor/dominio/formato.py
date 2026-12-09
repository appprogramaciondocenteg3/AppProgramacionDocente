"""Redondeo y formato de números como en el código antiguo.

``round`` de Python redondea al par (``round(2.5) == 2``) y ``Math.round`` de JS sube los .5
(``Math.round(2.5) == 3``, ``Math.round(-2.5) == -2``). Todo redondeo del motor usa ``redondear_js``.
Ver HANDOFF v2, «Requisitos de paridad Python ↔ JS».
"""

import math


def redondear_js(x: float) -> int:
    """``Math.round`` de JS: el entero más cercano y, en empate, hacia +∞.

    No usa ``floor(x + 0.5)``: esa suma se redondea en coma flotante y da 1 para
    0.49999999999999994, donde JS da 0. ``x - floor(x)`` es exacto salvo para negativos entre −0,5
    y 0, donde puede redondearse pero nunca baja de 0,5, así que el resultado sigue siendo 0.
    """
    piso = math.floor(x)
    return piso + 1 if x - piso >= 0.5 else piso


def _miles(entero: str) -> str:
    """«25700» → «25.700». Origen: PF_Todo.gs › pfMiles_"""
    grupos: list[str] = []
    while len(entero) > 3:
        grupos.insert(0, entero[-3:])
        entero = entero[:-3]
    grupos.insert(0, entero)
    return ".".join(grupos)


def _numero_a_texto_js(x: float) -> str:
    """``String(x)`` de JS para un número no negativo con a lo más un decimal."""
    if x.is_integer():
        return str(int(x))
    return repr(x)  # Python y JS usan la representación más corta que vuelve al mismo número


def formatear(x: float) -> str:
    """Cifra por semestre con un decimal y coma: 2.35 → «2,4»; 25700.5 → «25.700,5».

    «≈0» distingue «casi nada» de «nada». Simétrico: −2.35 → «-2,4».

    Origen: PF_Todo.gs › pfFmt_
    """
    n = 0.0 if math.isnan(x) else float(x)  # Number(x) || 0
    if n == 0:
        return "0"
    r = (-1 if n < 0 else 1) * redondear_js(abs(n) * 10) / 10
    if r == 0:
        return "≈0"
    partes = _numero_a_texto_js(abs(r)).split(".")
    decimales = "," + partes[1] if len(partes) > 1 and partes[1] else ""
    return ("-" if r < 0 else "") + _miles(partes[0]) + decimales
