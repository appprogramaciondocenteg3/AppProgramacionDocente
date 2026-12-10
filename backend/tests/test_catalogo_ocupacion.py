"""Paridad de la ocupación y las réplicas → motor.catalogo. HANDOFF §4.2, R-FOT-04.

pfOcupacionDesdeFotografia_ (l. 436), pfOcupacionCompleta_ (l. 450),
pfCambiarOcupacion_ (l. 458), pfCeros_ (l. 464), pfSumarBloques_ (l. 470),
pfLeerReplicas_ (l. 131).
"""

from __future__ import annotations

import pytest
from apoyo import a_js, json_js, pf_fixture

from motor.catalogo import (
    cambiar_ocupacion,
    ceros,
    construir_catalogo,
    leer_replicas,
    ocupacion_completa,
    ocupacion_desde_fotografia,
    sumar_bloques,
)
from motor.constantes import TOTAL_BLOQUES

# --- asertos de runTestsPF ---


def test_runtests_leer_replicas():
    assert leer_replicas("  ", 20) == 20  # l. 5885-5889
    assert leer_replicas("10", 20) == 10
    assert leer_replicas("veinte", 20) is None
    assert leer_replicas("2.5", 20) is None
    assert leer_replicas("0", 20) is None


def test_runtests_ocupacion_completa():
    catalogo = construir_catalogo(pf_fixture())  # l. 6087-6089, con el orden
    oc = ocupacion_completa(catalogo, [["ICI1111-01"], ["ICI1111-01", "ICI2222-01"]])
    assert list(oc.items()) == [("ICI1111-01", 2), ("ICI2222-01", 1), ("ICI3333-01", 0),
                                ("ICI4444-01", 0), ("ICI2222-02", 0)]


def test_ceros():
    assert ceros(TOTAL_BLOQUES) == [0] * 35
    assert ceros(0) == []
    for malo in (-1, 2.5, "3", None):
        with pytest.raises(ValueError):
            ceros(malo)


# --- comparación en vivo con Node ---

FOTOGRAFIAS = [
    [], [[]], [None, ["A-01"]], [["A-01", "B-01"], ["B-01"], ["A-01", "A-01"]],
    [["10", "2", "b", "a"], ["2", "1234567", "-1", "01"]],
    [["constructor", "b", "10"], ["constructor", "2"], ["__proto__", "toString"]],
    [[1, 2.5, True, None]], ["ab", "ba"],
    # Revisión de la Sesión 5 (H1): 5 y "5" son la misma clave en JS.
    [["5", 5], [5, "10", 10]],
]


@pytest.mark.parametrize("foto", FOTOGRAFIAS, ids=range(len(FOTOGRAFIAS)))
def test_ocupacion_igual_a_node(legacy_js, foto):
    js = legacy_js(f"m.pfOcupacionDesdeFotografia_({a_js(foto)})")
    assert json_js(ocupacion_desde_fotografia(foto)) == json_js(js)
    cat = {"paralelos": ["Z-01", "10", "b", "A-01", "__proto__", "constructor"]}
    js = legacy_js(f"m.pfOcupacionCompleta_({a_js(cat)}, {a_js(foto)})")
    assert json_js(ocupacion_completa(cat, foto)) == json_js(js)


@pytest.mark.parametrize("signo", [1, -1, 2.5])
def test_cambiar_ocupacion_igual_a_node(legacy_js, signo):
    inicial = {"A-01": 3, "B-01": 0, "C": "x", "D": ""}
    paralelos = ["A-01", "B-01", "nuevo", "7", "constructor", "C", "D", "__proto__", "A-01", 7]
    js = legacy_js(f"(function(){{var o={a_js(inicial)}; var r=m.pfCambiarOcupacion_(o,{a_js(paralelos)},{signo}); "
                   f"return [o, r === undefined]}})()")
    oc = dict(inicial)
    r = cambiar_ocupacion(oc, paralelos, signo)
    assert json_js([oc, r is None]) == json_js(js)


SUMAS = [
    ([0, 7, 34], 1), ([0, 0, 35, -1, 34.0], -1), (None, 1), ([], 1), (["5", "05", 2.5, None, True, "x"], 1),
    ([float("nan"), "0function Object() { [native code] }"], 1),
]


@pytest.mark.parametrize(("bloques", "signo"), SUMAS, ids=range(len(SUMAS)))
def test_sumar_bloques_igual_a_node(legacy_js, bloques, signo):
    conteos = ceros(TOTAL_BLOQUES)
    sumar_bloques(conteos, bloques, signo)
    lit = "NaN" if bloques and any(b != b for b in bloques if isinstance(b, float)) else None
    expr_b = a_js(bloques) if lit is None else "[NaN, " + a_js(bloques[1]) + "]"
    js = legacy_js(f"(function(){{var c=m.pfCeros_(35); m.pfSumarBloques_(c,{expr_b},{signo}); return c}})()")
    assert json_js(conteos) == json_js(js)


def test_sumar_bloques_en_conteos_cortos_igual_a_node(legacy_js):
    conteos = [0, "x", None]
    sumar_bloques(conteos, [1, 2, 6], 1)
    js = legacy_js("(function(){var c=[0,'x',undefined]; m.pfSumarBloques_(c,[1,2,6],1); return c})()")
    assert json_js(conteos) == json_js(js)


RESPUESTAS = ["", "  ", "10", " 10 ", "0010", "0", "1", "1000", "1001", "2.5", "1e2", "-3", "+3", "veinte",
              "١٢", "１２", "10\n", None, 7, 7.5, True, "﻿20"]


def test_leer_replicas_igual_a_node(legacy_js):
    js = legacy_js(f"{a_js(RESPUESTAS)}.map(function(t){{return m.pfLeerReplicas_(t, 20)}})")
    assert [leer_replicas(t, 20) for t in RESPUESTAS] == js


def test_cambiar_ocupacion_con_claves_int_como_node(legacy_js):
    # Tercera revisión de la Sesión 5 (H10): un dict de ocupación que llega con claves
    # int ({5: 1}) lanzaba TypeError al ordenar o dejaba 5 y "5" como dos claves. En JS
    # son la misma: pfCambiarOcupacion_({5: 1, x: 2}, [5, "x"], 1) → {"5": 2, "x": 3}.
    o = {5: 1, "x": 2}
    cambiar_ocupacion(o, [5, "x"], 1)
    assert json_js(o) == json_js(legacy_js('(function () { var o = {5: 1, x: 2}; m.pfCambiarOcupacion_(o, [5, "x"], 1); return o; })()'))
    assert list(o) == ["5", "x"]
    o = {5: 1}
    cambiar_ocupacion(o, ["6"], 1)
    assert list(o) == ["5", "6"]


def test_cambiar_ocupacion_rechaza_dos_claves_que_en_js_son_una():
    with pytest.raises(ValueError, match="misma clave"):
        cambiar_ocupacion({5: 1, "5": 2}, ["x"], 1)
