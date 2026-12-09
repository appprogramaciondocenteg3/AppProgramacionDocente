"""Paridad de pfFmt_ (l. 109) y pfMiles_ (l. 120) → motor.formato. HANDOFF §5.6.3."""

import json
import math
from decimal import Decimal
from fractions import Fraction

import pytest

from motor.formato import fmt, miles, recortar_js, redondear_js, texto_js


# --- G-03, parte de números (la de paralelos es del catálogo) ---

def test_g03_numeros(esperado):
    caso = esperado("G-03")
    entradas = caso["entradas"]["numeros"]
    resultado = caso["resultado"]["fmt"]
    assert [r["entrada"] for r in resultado] == entradas
    assert [fmt(x) for x in entradas] == [r["texto"] for r in resultado]


# --- Asertos de runTestsPF (PF_Todo.gs l. 5877-5894), tal cual ---

@pytest.mark.parametrize(
    "x, texto",
    [
        (40 / 20, "2"),            # formato entero
        (48 / 20, "2,4"),          # formato con coma
        (-47 / 20, "-2,4"),        # formato negativo
        (1 / 40, "≈0"),            # casi nada no es nada
        (0, "0"),                  # nada es cero
        (27000 / 20, "1.350"),     # miles en las cifras
        (23318 / 20, "1.165,9"),
        (-1234.5, "-1.234,5"),
        (999.94, "999,9"),
    ],
)
def test_runtestspf_fmt(x, texto):
    assert fmt(x) == texto


def test_runtestspf_miles():
    assert miles(25700) == "25.700"   # miles con punto
    assert miles(128) == "128"        # cifras cortas sin punto


# --- Math.round de JS ---

@pytest.mark.parametrize(
    "x, r",
    [
        (2.5, 3.0), (-2.5, -2.0), (0.5, 1.0), (-0.5, -0.0), (1.4, 1.0), (-1.6, -2.0),
        (23.5, 24.0), (-23.5, -23.0),
        (0.49999999999999994, 0.0),   # floor(x + 0.5) daría 1: Math.round da 0
        (4503599627370497.0, 4503599627370497.0),
    ],
)
def test_redondear_js(x, r):
    obtenido = redondear_js(x)
    assert obtenido == r
    assert math.copysign(1, obtenido) == math.copysign(1, r)


def test_redondear_js_no_finitos():
    assert redondear_js(math.inf) == math.inf
    assert math.isnan(redondear_js(math.nan))


# --- String(número) de JS ---

@pytest.mark.parametrize(
    "x, texto",
    [
        (2.0, "2"), (-0.0, "0"), (25700.5, "25700.5"), (0.1, "0.1"), (1e21, "1e+21"),
        (1.5e-7, "1.5e-7"), (0.000001, "0.000001"), (123456789012345680000.0, "123456789012345680000"),
        (math.inf, "Infinity"), (-math.inf, "-Infinity"), (math.nan, "NaN"), (7, "7"), (-3, "-3"),
    ],
)
def test_texto_js(x, texto):
    assert texto_js(x) == texto


# --- Comparación en vivo con el código antiguo (casos límite) ---

CASOS_FMT = [
    0.05, -0.05, 0.15, 1.45, 2.35, -2.35, 0.04, -0.04, 0.0499999, 9.95, 99.95, 999.95,
    1234567.25, -1234567.25, 25700.5, 1e15 + 0.3, 1e21, 1.5e22, 123.456, 7, -7,
    None, True, False, "3,5", " 12.25 ", "", "  ", "abc", "0x1A", "1e3", "+5", ".5", "5.",
    "-Infinity", "Infinity", "-0x1A", "1_000",
    # Enteros que no caben en un flotante: JS da ±Infinity.
    10**400, -(10**400), "0x" + "f" * 300, "1e400",
]
CASOS_MILES = [0, 7, 128, 1000, 25700, -1234567, 1234.5678, 1e21, "abc1234", "1234567", "", 0.5, 10**400, -(10**400)]


def test_fmt_en_vivo(legacy_js):
    # JSON no tiene NaN ni Infinity: se pasan como textos y se prueban aparte.
    js = legacy_js(f"{json.dumps(CASOS_FMT)}.map(function (x) {{ return m.pfFmt_(x); }})")
    assert [fmt(x) for x in CASOS_FMT] == js


def test_fmt_no_finitos_en_vivo(legacy_js):
    js = legacy_js("[m.pfFmt_(NaN), m.pfFmt_(Infinity), m.pfFmt_(-Infinity)]")
    assert [fmt(math.nan), fmt(math.inf), fmt(-math.inf)] == js


def test_miles_en_vivo(legacy_js):
    js = legacy_js(f"{json.dumps(CASOS_MILES)}.map(function (x) {{ return m.pfMiles_(x); }})")
    assert [miles(x) for x in CASOS_MILES] == js


# --- Tipos ---

def test_enteros_enormes_no_se_caen():
    assert fmt(10**400) == "Infinity"
    assert texto_js(10**400) == "Infinity"
    assert miles(-(10**400)) == "-Infinity"


def test_numeros_reales_de_otras_clases():
    """numbers.Real (Fraction, y numpy.int64/float64 si llegan de la importación) se aceptan."""
    assert fmt(Fraction(47, 20)) == "2,4"
    assert texto_js(Fraction(5, 2)) == "2.5"


@pytest.mark.parametrize("x", [Decimal("2.35"), [2.35], {"a": 1}, object()])
def test_tipos_no_previstos_avisan(x):
    """No valen 0 en silencio: un tipo inesperado es un error del que llama."""
    with pytest.raises(TypeError):
        fmt(x)
    with pytest.raises(TypeError):
        texto_js(x)


# --- String.prototype.trim() de JS ---

def test_recortar_js_como_trim(legacy_js):
    """Los caracteres del plano básico que trim() quita son exactamente los que quita recortar_js."""
    de_js = legacy_js(
        "(function () { var s = []; for (var i = 0; i < 0x10000; i++) {"
        " if (String.fromCharCode(i).trim() === '') s.push(i); } return s; })()"
    )
    de_python = [i for i in range(0x10000) if recortar_js(chr(i)) == ""]
    assert de_python == de_js
    assert recortar_js("﻿ ICI1241 　") == "ICI1241"
    assert recortar_js("\x85ICI1241\x1c") == "\x85ICI1241\x1c"  # str.strip() sí los quitaría
