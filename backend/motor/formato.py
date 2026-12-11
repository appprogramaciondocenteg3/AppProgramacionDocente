"""Cifras para mostrar: un decimal, coma decimal, punto de miles y «≈0».

Reproduce el redondeo y la conversión a texto de JavaScript. No uses ``round`` de
Python (redondea al par) ni ``str``/``repr`` de un flotante (``2.0`` en vez de ``2``).
HANDOFF §5.6.3.
"""

from __future__ import annotations

import math
import numbers
import re

# Espacios que recorta Number() de JS: WhiteSpace y LineTerminator (ECMA-262, StrWhiteSpaceChar).
_ESPACIOS_JS = (
    "\t\n\v\f\r            "
    "      　﻿"
)
_DECIMAL_JS = re.compile(r"[+-]?(?:Infinity|\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)", re.ASCII)
_ENTERO_BASE_JS = re.compile(r"0(?:[xX][0-9a-fA-F]+|[oO][0-7]+|[bB][01]+)", re.ASCII)
_MILES_JS = re.compile(r"\B(?=(\d{3})+(?!\d))", re.ASCII)


def redondear_js(x: float) -> float:
    """``Math.round`` de JS: entero más cercano; en el empate, hacia +∞ (-2.5 → -2).

    No es ``floor(x + 0.5)``: esa fórmula da 1 con 0.49999999999999994 y Math.round da 0.
    Conserva el -0 de JS (Math.round(-0.4) es -0).
    """
    if not math.isfinite(x):
        return x
    piso = float(math.floor(x))
    r = piso + 1.0 if x - piso >= 0.5 else piso
    return math.copysign(0.0, x) if r == 0 else r


def _texto_de_flotante(x: float) -> str:
    """``Number.prototype.toString()`` de JS (ECMA-262, Number::toString con base 10)."""
    if math.isnan(x):
        return "NaN"
    if x == 0:
        return "0"
    if x < 0:
        return "-" + _texto_de_flotante(-x)
    if math.isinf(x):
        return "Infinity"
    # repr da la representación más corta que vuelve al mismo flotante, igual que JS;
    # solo cambia la presentación, que se rehace con las reglas de JS.
    mantisa, _, exp = repr(x).partition("e")
    entera, _, fraccion = mantisa.partition(".")
    todas = entera + fraccion
    sin_ceros = todas.lstrip("0")
    n = len(entera) + (int(exp) if exp else 0) - (len(todas) - len(sin_ceros))
    cifras = sin_ceros.rstrip("0")
    k = len(cifras)
    if k <= n <= 21:
        return cifras + "0" * (n - k)
    if 0 < n <= 21:
        return cifras[:n] + "." + cifras[n:]
    if -6 < n <= 0:
        return "0." + "0" * (-n) + cifras
    e = n - 1
    signo = "+" if e >= 0 else "-"
    cuerpo = cifras if k == 1 else cifras[0] + "." + cifras[1:]
    return f"{cuerpo}e{signo}{abs(e)}"


def _a_flotante(x: int) -> float:
    """Entero de Python → flotante, como un literal de JS: ±Infinity si no cabe."""
    try:
        return float(x)
    except OverflowError:
        return math.inf if x > 0 else -math.inf


def texto_js(x: object) -> str:
    """``String(x)`` de JS para los tipos que llegan al motor (texto, número, bool, None).

    Acepta cualquier ``numbers.Real`` (también numpy). Otro tipo es un error del que llama.
    """
    if isinstance(x, str):
        return x
    if x is None:
        return "null"
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, numbers.Integral):
        return _texto_de_flotante(_a_flotante(int(x)))
    if isinstance(x, numbers.Real):
        return _texto_de_flotante(float(x))
    raise TypeError(f"texto_js no admite {type(x).__name__}")


def recortar_js(s: str) -> str:
    """``String.prototype.trim()`` de JS: quita sus espacios (no los de ``str.strip()``).

    JS recorta ``\\ufeff`` y no recorta ``\\x1c``–``\\x1f`` ni ``\\x85``; Python, al revés.
    """
    return s.strip(_ESPACIOS_JS)


def numero_js(x: object) -> float:
    """``Number(x)`` de JS para texto, número, bool y None.

    Acepta cualquier ``numbers.Real`` (también numpy). Otro tipo (Decimal, listas,
    fechas…) lanza ``TypeError`` en vez de valer 0 en silencio [PROP, SPEC motor-base].
    """
    if x is None:
        return 0.0
    if isinstance(x, bool):
        return 1.0 if x else 0.0
    if isinstance(x, numbers.Integral):
        return _a_flotante(int(x))
    if isinstance(x, numbers.Real):
        return float(x)
    if isinstance(x, str):
        t = x.strip(_ESPACIOS_JS)
        if t == "":
            return 0.0
        if _DECIMAL_JS.fullmatch(t):
            return float(t)
        if _ENTERO_BASE_JS.fullmatch(t):
            return _a_flotante(int(t, 0))
        return math.nan
    raise TypeError(f"numero_js no admite {type(x).__name__}")


def fmt(x: object) -> str:
    """Cifra por semestre con un decimal y coma: 2.35 → «2,4», 1234567.25 → «1.234.567,3».

    «0» es nada; «≈0» es algo que redondea a 0,0. El redondeo es simétrico
    (-2,35 → «-2,4»). Lo que no es número vale 0, como ``Number(x) || 0``.
    Quien llama ya dividió por las réplicas.

    Origen: PF_Todo.gs › pfFmt_
    """
    n = numero_js(x)
    if math.isnan(n) or n == 0:
        return "0"
    r = (-1.0 if n < 0 else 1.0) * redondear_js(abs(n) * 10) / 10
    if r == 0:
        return "≈0"
    partes = texto_js(abs(r)).split(".")
    decimales = "," + partes[1] if len(partes) > 1 and partes[1] else ""
    return ("-" if r < 0 else "") + miles(partes[0]) + decimales


def miles(n: object) -> str:
    """Punto cada tres cifras: 25700 → «25.700».

    Aplica la expresión del original a todo el texto, también tras un punto decimal
    (1234.5678 → «1.234.5.678»); ``fmt`` solo le pasa la parte entera.

    Origen: PF_Todo.gs › pfMiles_
    """
    return _MILES_JS.sub(".", texto_js(n))


# Clase de expresión regular con el ``\s`` de JS: el mismo conjunto que recorta ``trim()``.
ESPACIO_JS = "[" + re.escape(_ESPACIOS_JS) + "]"
_ESPACIOS_SEGUIDOS_JS = re.compile(ESPACIO_JS + "+")


def colapsar_espacios_js(s: str) -> str:
    """``s.replace(/\\s+/g, " ")`` de JS."""
    return _ESPACIOS_SEGUIDOS_JS.sub(" ", s)


# --- length y slice de JS (unidades UTF-16) ---

def _utf16(s: str) -> bytes:
    return s.encode("utf-16-le", "surrogatepass")


def largo_js(s: str) -> int:
    """``s.length`` de JS: un carácter fuera del plano básico cuenta 2."""
    return len(_utf16(s)) // 2


def cortar_js(s: str, inicio: int, fin: int | None = None) -> str:
    """``s.slice(inicio, fin)`` de JS, con índices en unidades UTF-16 (negativos desde el final).

    Puede partir un par sustituto, como JS: queda un sustituto suelto.
    """
    unidades = _utf16(s)
    n = len(unidades) // 2
    a = max(n + inicio, 0) if inicio < 0 else min(inicio, n)
    if fin is None:
        b = n
    else:
        b = max(n + fin, 0) if fin < 0 else min(fin, n)
    if a >= b:
        return ""
    return unidades[2 * a : 2 * b].decode("utf-16-le", "surrogatepass")


def orden_utf16_js(x: object) -> bytes:
    """Clave de ``lista.sort()`` sin comparador: ``String(x)`` por unidades UTF-16.

    Python ordena por puntos de código: un emoji (sustitutos ``\\ud83d…``) va antes que
    ``\\uff21`` en JS y después en Python.
    """
    return texto_js(x).encode("utf-16-be", "surrogatepass")


DIGITOS_36 = "0123456789abcdefghijklmnopqrstuvwxyz"


def base36_js(n: int) -> str:
    """``n.toString(36)`` de JS para un entero ``n`` ≥ 0 (cifras en minúscula).

    Sale de ``fotografia/codificacion`` en la Sesión 9: también la usan las huellas de ``vigencia``.
    """
    if n == 0:
        return "0"
    cifras = []
    while n:
        n, r = divmod(n, 36)
        cifras.append(DIGITOS_36[r])
    return "".join(reversed(cifras))


def unidades_utf16(s: str) -> list[int]:
    """Las unidades UTF-16 de ``s`` (``charCodeAt`` de cada posición)."""
    b = s.encode("utf-16-le", "surrogatepass")
    return [b[i] | (b[i + 1] << 8) for i in range(0, len(b), 2)]
