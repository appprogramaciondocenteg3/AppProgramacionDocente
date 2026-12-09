"""Paridad sobre el escenario demo (fixtures/escenario-demo/): 1.200 alumnos simulados, R = 20.

Cubre lo que el escenario B no alcanza: listas del semestre leídas de tablas (R-CAT-02), curso de
servicio fuera de la lista, réplica, A3, combinaciones repetidas al reubicar y la estimación.
"""

from functools import cache
from typing import Any

import pytest

from motor.dominio.catalogo import config_con_listas
from motor.dominio.config import Config
from motor.dominio.fotografia import codificar, estimacion
from motor.dominio.modelo import DatosSemestre
from motor.dominio.movimientos import aplicar_movimiento, sugerencias
from motor.dominio.normalizacion import normalizar_paralelo
from motor.dominio.simulacion import Simulacion, simular
from tests.escenario_neutro import datos_y_config
from tests.paridad import como_js, escenario, esperados
from tests.test_catalogo import _comparar

ESPERADO = esperados("escenario-demo")


@cache
def demo() -> tuple[DatosSemestre, Config, Simulacion]:
    datos, config = datos_y_config(escenario("escenario-demo/escenario"))
    config = config_con_listas(datos, config)
    return datos, config, simular(datos, config)


def test_listas_del_semestre() -> None:
    _, config, _ = demo()
    assert list(config.asignaturas_semestre or []) == ESPERADO["listas"]["asignaturasSemestre"]
    assert list(config.paralelos_cursos or []) == ESPERADO["listas"]["paralelosCursos"]
    assert "FIS1001" in (config.asignaturas_semestre or ())  # sumada desde la hoja de cursos


def test_catalogo_fotografia_y_resumen() -> None:
    _, _, sim = demo()
    _comparar(sim.catalogo, ESPERADO["catalogo"])
    con = ESPERADO["conMejoraLocal"]
    assert sim.fotografia.alumnos and len(sim.fotografia.alumnos) == 1200
    assert codificar(sim.fotografia.alumnos) == con["pf1"]
    assert como_js(sim.ocupacion) == con["ocupacion"]
    assert como_js(sim.estado) == con["estado"]
    assert como_js(sim.resumen) == con["resumen"]
    assert como_js(sim.razones) == con["razones"]


def test_estimacion_por_paralelo() -> None:
    _, config, sim = demo()
    e = ESPERADO["estimaciones"]
    valores = []
    for p in e["paralelos"]:
        n = estimacion(sim.ocupacion, normalizar_paralelo(p) or "", config.replicas)
        valores.append(["" if n is None else n])
    assert valores == e["valores"]


def test_movimientos_con_reubicacion() -> None:
    _, _, sim = demo()
    assert len(ESPERADO["movimientos"]) > 60
    for caso in ESPERADO["movimientos"]:
        r = aplicar_movimiento(sim.estado, sim.contexto, caso["paralelo"], caso["desde"], caso["hasta"], True)
        assert como_js(r.estado) == caso["estado"], caso["resumen"]
        assert como_js(r.reubicaciones) == caso["reubicaciones"], caso["resumen"]
        assert {k: v for k, v in como_js(r.resumen).items() if k != "conflictos"} == caso["resumen"]


@pytest.mark.parametrize("caso", ESPERADO["sugerencias"], ids=[c["paralelo"] for c in ESPERADO["sugerencias"]])
def test_sugerencias(caso: dict[str, Any]) -> None:
    _, _, sim = demo()
    assert como_js(sugerencias(sim.estado, sim.contexto, caso["paralelo"], caso["desde"], 35, True)) == caso["lista"]
