"""Paridad de azar, normalización y formato con el código antiguo (G-01, G-03, B-01 a B-03)."""

from typing import Any

import pytest

from motor.dominio.azar import barajar, mulberry32
from motor.dominio.formato import formatear, redondear_js
from motor.dominio.normalizacion import (
    asignatura_de_paralelo,
    es_externo,
    normalizar_asignatura,
    normalizar_dia,
    normalizar_paralelo,
)
from tests.paridad import esperados

UNIDADES = esperados("unidades")


def _ids(casos: list[dict[str, Any]], clave: str = "entrada") -> list[str]:
    return [repr(c[clave]) for c in casos]


# --- Valores copiados del HANDOFF (G-01 y G-03) ------------------------------------------------


def test_g01_mulberry32_12345() -> None:
    r = mulberry32(12345)
    assert [r(), r(), r()] == [0.9797282677609473, 0.3067522644996643, 0.484205421525985]


@pytest.mark.parametrize(("entrada", "paralelo", "asignatura"), [
    ("ICI1241-1", "ICI1241-01", "ICI1241"),
    ("ICI124101", "ICI1241-01", "ICI1241"),
    ("FIN100-14-6", "FIN100-14-06", "FIN100-14"),
    ("MAT1002-X", "MAT1002-0X", "MAT1002"),   # B-03
    ("IER010-100", "IER010-100", "IER010-"),  # B-02
])
def test_g03_paralelos(entrada: str, paralelo: str, asignatura: str) -> None:
    assert normalizar_paralelo(entrada) == paralelo
    assert asignatura_de_paralelo(paralelo) == asignatura


def test_g03_no_son_paralelos_y_externos() -> None:
    assert normalizar_paralelo("ABC12") is None
    assert normalizar_paralelo("CLAVE PROTEGIDA") is None
    assert not es_externo("MAT1002-X")  # B-03: solo -XX es de servicio
    assert es_externo("MAT1000-XX")


def test_g03_b01_sigla_con_guion() -> None:
    assert normalizar_asignatura("FIN100-14", {"FIN100-14"}, corregir=False) == "FIN100"
    assert normalizar_asignatura("FIN100-14", {"FIN100-14"}, corregir=True) == "FIN100-14"


@pytest.mark.parametrize(("numero", "texto"), [
    (2.35, "2,4"), (-2.35, "-2,4"), (0.04, "≈0"), (25700.5, "25.700,5"), (1234567.25, "1.234.567,3"),
])
def test_g03_formato(numero: float, texto: str) -> None:
    assert formatear(numero) == texto


def test_redondeo_como_math_round_de_js() -> None:
    assert [redondear_js(x) for x in (0.5, 1.5, 2.5, -0.5, -1.5, -2.5, 0.49999999999999994)] == [1, 2, 3, 0, -1, -2, 0]


# --- Paridad completa contra fixtures/esperados/unidades.json ---------------------------------


@pytest.mark.parametrize("caso", UNIDADES["mulberry32"], ids=_ids(UNIDADES["mulberry32"], "semilla"))
def test_paridad_mulberry32(caso: dict[str, Any]) -> None:
    r = mulberry32(caso["semilla"])
    assert [r() for _ in caso["valores"]] == caso["valores"]


@pytest.mark.parametrize("caso", UNIDADES["barajar"], ids=[str(len(c["entrada"])) for c in UNIDADES["barajar"]])
def test_paridad_barajar(caso: dict[str, Any]) -> None:
    assert barajar(list(caso["entrada"]), mulberry32(caso["semilla"])) == caso["salida"]


@pytest.mark.parametrize("caso", UNIDADES["normalizarParalelo"], ids=_ids(UNIDADES["normalizarParalelo"]))
def test_paridad_normalizar_paralelo(caso: dict[str, Any]) -> None:
    salida = normalizar_paralelo(caso["entrada"])
    assert salida == caso["salida"]
    assert (None if salida is None else asignatura_de_paralelo(salida)) == caso["asignatura"]
    assert es_externo(caso["entrada"]) == caso["externo"]


@pytest.mark.parametrize("caso", UNIDADES["normalizarCurso"],
                         ids=[f"{c['entrada']!r}-{c['corregir']}" for c in UNIDADES["normalizarCurso"]])
def test_paridad_normalizar_asignatura(caso: dict[str, Any]) -> None:
    catalogo = {"FIN100-14", "ICI1241"}
    assert normalizar_asignatura(caso["entrada"], catalogo, corregir=caso["corregir"]) == caso["salida"]


@pytest.mark.parametrize("caso", UNIDADES["normalizarDia"], ids=_ids(UNIDADES["normalizarDia"]))
def test_paridad_normalizar_dia(caso: dict[str, Any]) -> None:
    assert normalizar_dia(caso["entrada"]) == caso["salida"]


@pytest.mark.parametrize("caso", UNIDADES["formato"], ids=_ids(UNIDADES["formato"]))
def test_paridad_formato(caso: dict[str, Any]) -> None:
    assert formatear(caso["entrada"]) == caso["salida"]
