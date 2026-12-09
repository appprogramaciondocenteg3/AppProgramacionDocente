"""Paridad de pfRandom_ (PF_Todo.gs l. 144) → motor.azar.mulberry32. HANDOFF §5.1."""

import json

import pytest

from motor.azar import mulberry32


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


@pytest.mark.parametrize("semilla", [True, 1.5, "12345", None])
def test_semilla_no_entera_se_rechaza(semilla):
    with pytest.raises(TypeError):
        mulberry32(semilla)


@pytest.mark.parametrize("semilla", [0, 1, 99, 12345, -1, -12345, 2**32, 2**32 + 12345, 2**53, 0xFFFFFFFF])
def test_paridad_en_vivo_200_valores(legacy_js, semilla):
    """Semillas negativas o fuera de 32 bits: se reducen como `semilla >>> 0`."""
    js = legacy_js(
        f"(function () {{ var r = m.pfRandom_({json.dumps(semilla)}), s = [];"
        " for (var i = 0; i < 200; i++) s.push(r()); return s; })()"
    )
    rnd = mulberry32(semilla)
    assert [rnd() for _ in range(200)] == js
