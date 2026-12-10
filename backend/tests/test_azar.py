"""Paridad de pfRandom_ (PF_Todo.gs l. 144) → motor.azar.mulberry32. HANDOFF §5.1."""

import json
import math

import pytest

from motor.azar import barajar, mulberry32


def test_g01_tres_primeros_valores_semilla_12345(esperado):
    caso = esperado("G-01")
    rnd = mulberry32(caso["entradas"]["semilla"])
    obtenidos = [rnd() for _ in caso["resultado"]]
    assert obtenidos == caso["resultado"]  # igualdad exacta, no aproximada


def test_misma_semilla_misma_secuencia():
    a, b = mulberry32(7), mulberry32(7)
    assert [a() for _ in range(50)] == [b() for _ in range(50)]


def test_generadores_independientes():
    a = mulberry32(12345)
    a()
    b = mulberry32(12345)
    assert b() == mulberry32(12345)()


def test_valores_en_rango_0_1():
    rnd = mulberry32(99)
    for _ in range(2000):
        assert 0.0 <= rnd() < 1.0


def test_semilla_12345_0_igual_que_12345():
    """Una configuración leída de JSON o XLSX puede traer 12345.0: no debe caerse."""
    assert mulberry32(12345.0)() == mulberry32(12345)()


def test_semilla_de_tipo_no_previsto_se_rechaza():
    with pytest.raises(TypeError):
        mulberry32([12345])


SEMILLAS = [
    0, 1, 99, 12345, -1, -12345, 2**32, 2**32 + 12345, 2**53, 0xFFFFFFFF,
    # Mayores que 2^53: JS redondea a flotante antes de `>>> 0`.
    2**53 + 1, 2**60 + 7, -(2**53) - 3, 10**400,
    # No enteras: ToUint32 de JS (trunca hacia 0; NaN, null e ±Infinity dan 0).
    12345.0, 1.5, -1.5, -2.9, 1e300, "12345", " 7 ", "abc", "", None, True, False,
]


@pytest.mark.parametrize("semilla", SEMILLAS, ids=repr)
def test_paridad_en_vivo_200_valores(legacy_js, semilla):
    """La semilla pasa por `semilla >>> 0` (ToUint32), como en el original."""
    js = legacy_js(
        f"(function () {{ var r = m.pfRandom_({json.dumps(semilla)}), s = [];"
        " for (var i = 0; i < 200; i++) s.push(r()); return s; })()"
    )
    rnd = mulberry32(semilla)
    assert [rnd() for _ in range(200)] == js


def test_semillas_no_finitas_en_vivo(legacy_js):
    js = legacy_js(
        "[NaN, Infinity, -Infinity].map(function (s) { var r = m.pfRandom_(s); return [r(), r()]; })"
    )
    py = []
    for s in (math.nan, math.inf, -math.inf):
        r = mulberry32(s)
        py.append([r(), r()])
    assert py == js


# --- barajar (pfBarajar_, l. 155): Sesión 5 ---

@pytest.mark.parametrize("semilla", [0, 1, 12345, 2**31, 987654321])
def test_barajar_igual_a_node(legacy_js, semilla):
    """Misma permutación que pfBarajar_ con pfRandom_, para varios largos, y la misma lista."""
    largos = [0, 1, 2, 3, 7, 35, 200]
    js = legacy_js(
        f"(function () {{ var r = m.pfRandom_({semilla}); return {json.dumps(largos)}.map(function (n) {{"
        " var a = []; for (var i = 0; i < n; i++) a.push(i); var b = m.pfBarajar_(a, r);"
        " return [b, b === a, r()]; }); })()"
    )
    rnd = mulberry32(semilla)
    py = []
    for n in largos:
        a = list(range(n))
        b = barajar(a, rnd)
        py.append([b, b is a, rnd()])
    assert py == js
