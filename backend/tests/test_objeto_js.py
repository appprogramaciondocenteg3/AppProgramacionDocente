"""Semántica de objetos de JS → motor.objeto_js (SPEC catalogo-grilla, P-01)."""

from __future__ import annotations

import math

import pytest
from apoyo import json_js

from motor.azar import mulberry32
from motor.objeto_js import PROTOTIPO, clave_js, en_objeto, ordenar_claves, ordenar_numeros, pares_for_in, verdadero


def _listas_sin_nan():
    rnd = mulberry32(2026)
    listas = [[], [0], [3, 1, 2], [-1, 0.5, -0.5, 2], list(range(9, -1, -1))]
    for _ in range(400):
        n = 1 + math.floor(rnd() * 80)
        listas.append([math.floor(rnd() * 20) - 5 + (0.5 if rnd() < 0.1 else 0) for _ in range(n)])
    return listas


def _literal_js(listas):
    return "[" + ",".join("[" + ",".join("NaN" if x != x else repr(x) for x in li) + "]" for li in listas) + "]"


def _ordenar_en_node(legacy_js, listas):
    return legacy_js(f"{_literal_js(listas)}.map(function (a) {{ return a.sort(function (x, y) {{ return x - y; }}); }})")


def test_ordenar_numeros_sin_nan_igual_a_node(legacy_js):
    # Sin NaN el comparador es consistente y el resultado está definido por el estándar:
    # se compara en vivo con cualquier Node.
    listas = _listas_sin_nan()
    assert [json_js(ordenar_numeros(li)) for li in listas] == [json_js(x) for x in _ordenar_en_node(legacy_js, listas)]


N = math.nan
# Tercera revisión de la Sesión 5 (H8). Con NaN, `x - y` no es un comparador consistente y
# el estándar deja el orden a la implementación: Node 22 (V8 12.4) y Node 26 (V8 14.6) dan
# resultados distintos, y no se sabe qué V8 usa Apps Script. Se fija el de V8 14.6 (Node
# 26.15.0), escrito aquí y no comparado en vivo, para que la prueba no dependa de la
# versión de Node instalada. Decisión del equipo [PROP]: SPEC catalogo-grilla, «H8».
CON_NAN_V8_14_6 = [
    ([N], [N]),
    ([N, 1], [N, 1]),
    ([1, N], [1, N]),
    ([3, N, 1, 2], [3, N, 1, 2]),
    ([2, 1, N, 0, -1], [-1, 0, 1, 2, N]),
    ([1, 8, N, 1], [1, 1, 8, N]),  # Node 22: [1, 8, NaN, 1]
    ([1, N, 8, 1], [1, N, 1, 8]),
    ([N, 1, 6, N, 4, 1, N], [N, 1, 1, 4, 6, N, N]),  # Node 22: [NaN, 1, 1, 6, NaN, 4, NaN]
    ([9, 8, N, 7, 6, 5, 4, 3, 1, 2], [1, 2, 3, 4, 5, 6, 7, 8, 9, N]),
    ([0, 1, N, 2, 3, 4, 5, 6, 0], [0, 1, N, 0, 2, 3, 4, 5, 6]),
    ([5, 4, 3, 2, 1, 0, N, 7, 6], [0, 1, 2, 3, 4, 5, N, 6, 7]),
]


@pytest.mark.parametrize(("lista", "v8_14_6"), CON_NAN_V8_14_6)
def test_ordenar_numeros_con_nan_fijado_en_v8_14_6(lista, v8_14_6):
    assert json_js(ordenar_numeros(lista)) == json_js(v8_14_6)


def _sort_v8_12(a):
    """TimSort de V8 12 (Node 22) para menos de 64 elementos: corrida inicial desde 2 elementos
    y luego inserción binaria. Solo para la prueba de abajo; el motor no lo usa."""
    a = list(a)
    if len(a) < 2:
        return a
    corrida, descendente = 2, a[1] - a[0] < 0
    for i in range(2, len(a)):
        order = a[i] - a[i - 1]
        if (order >= 0) if descendente else (order < 0):
            break
        corrida += 1
    if descendente:
        a[:corrida] = a[:corrida][::-1]
    for inicio in range(corrida, len(a)):
        pivote, izq, der = a[inicio], 0, inicio
        while izq < der:
            medio = izq + ((der - izq) >> 1)
            if pivote - a[medio] < 0:
                der = medio
            else:
                izq = medio + 1
        a[izq + 1 : inicio + 1] = a[izq:inicio]
        a[izq] = pivote
    return a


def test_ordenar_numeros_forma_del_catalogo_no_depende_de_v8(legacy_js):
    # En construir_catalogo la lista siempre llega como ids enteros ascendentes y después
    # los NaN (claves de índice primero en for…in; los NaN vienen de una celda de bloque
    # «constructor», P-01). Con esa forma Node 22 y Node 26 dan lo mismo: la lista tal cual.
    assert [json_js(_sort_v8_12(li)) for li, _ in CON_NAN_V8_14_6[5:8:2]] == [
        json_js([1, 8, N, 1]), json_js([N, 1, 1, 6, N, 4, N])]  # lo que dio Node 22
    rnd = mulberry32(35)
    listas = []
    for _ in range(200):
        ids = sorted({math.floor(rnd() * 35) for _ in range(1 + math.floor(rnd() * 35))})
        listas.append(ids + [N] * (1 + math.floor(rnd() * 3)))
    for li in listas:
        assert json_js(ordenar_numeros(li)) == json_js(li) == json_js(_sort_v8_12(li))
    assert [json_js(li) for li in listas] == [json_js(x) for x in _ordenar_en_node(legacy_js, listas)]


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


def test_orden_de_claves_float_como_node(legacy_js):
    # Tercera revisión de la Sesión 5 (H9): 5.0 y -0.0 son las claves "5" y "0" de JS, de
    # índice; antes quedaban en orden de inserción, detrás de "b".
    js = legacy_js("(function () { var o = {b: 1}; o[5.0] = 2; o[-0] = 3; o[1.5] = 4; o[true] = 5; return Object.keys(o); })()")
    d = {"b": 1, 5.0: 2, -0.0: 3, 1.5: 4, True: 5}
    assert [clave_js(k) for k in ordenar_claves(d)] == js == ["0", "5", "b", "1.5", "true"]
    assert [k for k, _ in pares_for_in(d)] == js


def test_en_objeto_y_verdadero():
    assert en_objeto("constructor", {}) and en_objeto("a", {"a": 0}) and not en_objeto("a", {})
    assert [verdadero(x) for x in (None, False, 0, math.nan, "", [], {}, "0", -1)] == [
        False, False, False, False, False, True, True, True, True]
