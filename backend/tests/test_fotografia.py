"""Paridad de la fotografía (G-04, G-05) y de las ventanas (G-02, R-MET-01 a R-MET-03)."""

from typing import Any

import pytest

from motor.dominio.catalogo import construir_catalogo, cursos_por_alumno
from motor.dominio.fotografia import Fotografia, codificar, construir_fotografia, ocupacion_completa
from motor.dominio.ventanas import (
    bloques_desde_conteos,
    ceros,
    choques,
    sumar_bloques,
    ventana,
    ventana_cruda,
    ventana_de_conteos,
)
from tests.escenario_neutro import datos_y_config
from tests.paridad import escenario, esperados

ESC_B = escenario("escenario-prueba-B")
VENTANAS = esperados("unidades")["ventanas"]


def _fotografia_b(mejora_local: bool) -> Fotografia:
    datos, config = datos_y_config(ESC_B, mejora_local)
    cat = construir_catalogo(datos, config)
    return construir_fotografia(cursos_por_alumno(datos.prediccion, cat, config), cat, config)


@pytest.mark.parametrize(("golden", "mejora_local"), [("G-04", True), ("G-05", False)])
def test_pf1_del_handoff(golden: str, mejora_local: bool) -> None:
    assert ESC_B["esperados_handoff"][golden]["mejoraLocal"] is mejora_local
    assert codificar(_fotografia_b(mejora_local).alumnos) == ESC_B["esperados_handoff"][golden]["pf1"]


@pytest.mark.parametrize(("clave", "mejora_local"), [("conMejoraLocal", True), ("sinMejoraLocal", False)])
def test_paridad_fotografia_escenario_b(clave: str, mejora_local: bool) -> None:
    esperado = esperados("escenario-B")[clave]
    datos, config = datos_y_config(ESC_B, mejora_local)
    cat = construir_catalogo(datos, config)
    foto = construir_fotografia(cursos_por_alumno(datos.prediccion, cat, config), cat, config)
    assert foto.alumnos == esperado["fotografia"]
    assert codificar(foto.alumnos) == esperado["pf1"]
    assert foto.ocupacion == esperado["ocupacion"]
    assert ocupacion_completa(cat, foto.alumnos) == esperado["ocupacion"]


def test_g02_ventanas_del_handoff() -> None:
    assert ventana([0, 2, 4], 4) == 3
    assert (ventana_cruda([0, 6]), ventana([0, 6], 4)) == (6, 8)
    assert (ventana_cruda([0, 0]), ventana([0, 0], 4), choques([0, 0])) == (7, 13, 1)


def _umbrales_numericos(caso: dict[str, Any]) -> list[dict[str, Any]]:
    """El código antiguo acepta cualquier texto como V; el dominio nuevo recibe un número o None."""
    return [p for p in caso["penalizada"] if p["ventanaIdeal"] is None or isinstance(p["ventanaIdeal"], int | float)]


@pytest.mark.parametrize("caso", VENTANAS, ids=[str(c["bloques"]) for c in VENTANAS])
def test_paridad_ventanas(caso: dict[str, Any]) -> None:
    bloques = caso["bloques"]
    assert ventana_cruda(bloques) == caso["cruda"]
    assert choques(bloques) == caso["choques"]
    conteos = ceros()
    sumar_bloques(conteos, bloques, 1)
    assert sorted(bloques_desde_conteos(conteos)) == sorted(bloques)
    for p in _umbrales_numericos(caso):
        assert ventana(bloques, p["ventanaIdeal"]) == p["valor"]
        assert ventana_de_conteos(conteos, p["ventanaIdeal"]) == p["valor"]
