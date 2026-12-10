"""Semántica de objetos de JS → motor.objeto_js (SPEC catalogo-grilla, P-01)."""

from __future__ import annotations

import math

import pytest
from apoyo import json_js

from motor.azar import mulberry32
from motor.objeto_js import PROTOTIPO, en_objeto, ordenar_claves, ordenar_numeros, verdadero


def _listas_con_nan():
    rnd = mulberry32(2026)
    listas = [[], [math.nan], [math.nan, 1], [1, math.nan], [3, math.nan, 1, 2], [2, 1, math.nan, 0, -1], [1, 8, math.nan, 1], [1, math.nan, 8, 1],
              [9, 8, math.nan, 7, 6, 5, 4, 3, 1, 2], [0, 1, math.nan, 2, 3, 4, 5, 6, 0]]
    for _ in range(400):
        n = 1 + math.floor(rnd() * 63)
        listas.append([math.nan if rnd() < 0.3 else math.floor(rnd() * 10) for _ in range(n)])
    return listas


def test_ordenar_numeros_igual_a_v8(legacy_js):
    listas = _listas_con_nan()
    literal = "[" + ",".join("[" + ",".join("NaN" if x != x else str(x) for x in li) + "]" for li in listas) + "]"
    js = legacy_js(f"{literal}.map(function (a) {{ return a.sort(function (x, y) {{ return x - y; }}); }})")
    assert [json_js(ordenar_numeros(li)) for li in listas] == [json_js(x) for x in js]


def test_ordenar_numeros_largo_con_nan():
    with pytest.raises(NotImplementedError):
        ordenar_numeros([math.nan] * 64)
    assert ordenar_numeros(list(range(100, 0, -1))) == list(range(1, 101))


def test_prototipo_igual_a_node(legacy_js):
    js = legacy_js("(function () { var o = {}; return Object.getOwnPropertyNames(Object.prototype)"
                   ".map(function (k) { return [k, '' + o[k], 0 + o[k]]; }); })()")
    assert [[k, v, "0" + v] for k, v in PROTOTIPO.items()] == js


def test_orden_de_claves_igual_a_node(legacy_js):
    claves = ["b", "10", "2", "a", "01", "-1", "4294967294", "4294967295", "1.5", "0"]
    js = legacy_js("(function(){var o={};" + "".join(f"o[{k!r}]=1;" for k in claves) + "return Object.keys(o)})()")
    assert list(ordenar_claves({k: 1 for k in claves})) == js
    assert list(ordenar_claves({34: 1, "x": 1, 0: 1})) == [0, 34, "x"]


def test_en_objeto_y_verdadero():
    assert en_objeto("constructor", {}) and en_objeto("a", {"a": 0}) and not en_objeto("a", {})
    assert [verdadero(x) for x in (None, False, 0, math.nan, "", [], {}, "0", -1)] == [
        False, False, False, False, False, True, True, True, True]
