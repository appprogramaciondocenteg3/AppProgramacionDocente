"""Carga del profesor (V-19, Sesión RC6): casos calculados a mano en specs/carga-profesor/SPEC.md.

Datos inventados. La grilla ``_grilla()`` es la del SPEC («Criterios de aceptación»).
"""

from __future__ import annotations

import copy
from typing import Any

import pytest

from apoyo_importacion import grilla_minima
from motor.cambios import corregir_profesor, trabajo_inicial
from motor.carga import carga_profesores
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.recursos import construir_recursos

PREDICCION = [["rut", "asignaturas"], [1, "AAA1001, BBB2002"], [2, "CCC3003, EEE5005"]]
TABLA = {
    "BBB2002-01": {"LABORATORIO": {"profesores": ["DIEGO"], "origen": "hoja"}},
    "CCC3003-01": {"CATEDRA": {"profesores": ["BETO", "ELISA"], "origen": "editada"},
                   "AYUDANTIA": {"profesores": ["ANA"], "origen": "hoja"}},
    "AAA1001-01": {"TALLER": {"profesores": [], "origen": "editada"}},
}


def _config() -> dict[str, Any]:
    return {**config_por_defecto(), "salasReplica": {"S3": "S1"}}


def _grilla() -> list[list[Any]]:
    """Fila de la hoja = 3 + id del bloque; salas 0, 1 y 2 son S1, S2 y S3 (S3 réplica de S1)."""
    return grilla_minima({
        (3, 0): ["AAA1001-1", "CATEDRA", "ANA, BETO"], (3, 1): ["BBB2002-1", "CATEDRA", "carla, DIEGO"],
        (3, 2): ["AAA1001-1", "CATEDRA", "ANA, BETO"],
        (4, 0): ["AAA1001-1", "TALLER", "ANA, BETO"],
        (5, 0): ["AAA1001-1", "LABORATORIO", "ANA, BETO"], (5, 1): ["AAA1001-1", "LABORATORIO", "ANA, BETO"],
        (6, 0): ["BBB2002-1", "LABORATORIO", "CARLA, DIEGO"],
        (7, 1): ["CCC3003-1", "CATEDRA", "ana"],
        (8, 0): ["CCC3003-1", "AYUDANTIA", "ANA"],
        (10, 0): ["DDD4004-1", "CATEDRA", ""],
        (11, 0): ["EEE5005-1", "CATEDRA", "HUGO"], (11, 1): ["FFF6006-1", "CATEDRA", "HUGO"],
    }, salas=3)


def _f(profesor: str, catedra: int, taller: int, laboratorio: int, horas: float, *paralelos: str) -> dict[str, Any]:
    return {"profesor": profesor, "catedra": catedra, "taller": taller, "laboratorio": laboratorio,
            "bloques": catedra + taller + laboratorio, "horas": horas, "paralelos": list(paralelos)}


@pytest.fixture
def cat() -> dict[str, Any]:
    return construir_catalogo(_grilla(), _config())


def test_la_grilla_es_la_del_spec(cat: dict[str, Any]) -> None:
    replicas = [(e["paralelo"], e["bloque"]) for e in cat["entradas"] if e["replica"]]
    assert replicas == [("AAA1001-01", 0)]
    assert len(cat["entradas"]) == 12


def test_caso_1_sin_tabla(cat: dict[str, Any]) -> None:
    assert carga_profesores(cat, horas_por_bloque=1.5) == [
        _f("ANA", 2, 0, 1, 4.5, "AAA1001-01", "CCC3003-01"),
        _f("BETO", 0, 1, 0, 1.5, "AAA1001-01"),
        _f("carla", 1, 0, 1, 3.0, "BBB2002-01"),
        _f("DIEGO", 1, 0, 1, 3.0, "BBB2002-01"),
        _f("HUGO", 2, 0, 0, 3.0, "EEE5005-01", "FFF6006-01"),
    ]


def test_caso_2_con_tabla(cat: dict[str, Any]) -> None:
    assert carga_profesores(cat, None, TABLA, horas_por_bloque=1.5) == [
        _f("ANA", 1, 0, 1, 3.0, "AAA1001-01"),
        _f("BETO", 1, 0, 0, 1.5, "CCC3003-01"),
        _f("carla", 1, 0, 0, 1.5, "BBB2002-01"),
        _f("DIEGO", 1, 0, 1, 3.0, "BBB2002-01"),
        _f("ELISA", 1, 0, 0, 1.5, "CCC3003-01"),
        _f("HUGO", 2, 0, 0, 3.0, "EEE5005-01", "FFF6006-01"),
    ]


def test_caso_3_horas_por_bloque(cat: dict[str, Any]) -> None:
    filas = {f["profesor"]: f["horas"] for f in carga_profesores(cat, horas_por_bloque=2)}
    assert filas == {"ANA": 6, "BETO": 2, "carla": 4, "DIEGO": 4, "HUGO": 4}
    assert all(isinstance(h, int) for h in filas.values())


@pytest.mark.parametrize("horas", [0, -1, "1.5", None, True, float("nan"), float("inf")])
def test_caso_4_horas_invalidas(cat: dict[str, Any], horas: Any) -> None:
    with pytest.raises(ValueError, match="horas_por_bloque"):
        carga_profesores(cat, horas_por_bloque=horas)


def test_caso_5_taller_por_horas_mallas() -> None:
    """Sin clase de taller en la grilla, el taller de MALLAS separa «A, B» (R-PRO-02)."""
    grilla = grilla_minima({(3, 0): ["GGG7007-1", "CATEDRA", "IRENE, JUAN"]})
    cat = construir_catalogo(grilla, config_por_defecto())
    sin = carga_profesores(cat, horas_por_bloque=1)
    con = carga_profesores(cat, {"GGG7007": {"TALLER": 2}}, horas_por_bloque=1)
    assert [f["profesor"] for f in sin] == ["IRENE", "JUAN"]
    assert [f["profesor"] for f in con] == ["IRENE"]


def test_caso_6_correccion_del_trabajo_cuenta() -> None:
    cfg = _config()
    t = trabajo_inicial(_grilla(), PREDICCION, cfg, 1, False)
    t = corregir_profesor(t, cfg, "EEE5005-01", "CATEDRA", ["ELISA"])
    cat = construir_catalogo(t["grilla"], cfg)
    filas = carga_profesores(cat, cfg.get("horasMallas"), t["profesoresPorActividad"], horas_por_bloque=1)
    por_nombre = {f["profesor"]: f for f in filas}
    assert por_nombre["HUGO"] == _f("HUGO", 1, 0, 0, 1, "FFF6006-01")
    assert por_nombre["ELISA"] == _f("ELISA", 1, 0, 0, 1, "EEE5005-01")


def test_caso_7_igual_que_los_recursos(cat: dict[str, Any]) -> None:
    """Cada profesor suma los bloques en que ``profesorEnBloque`` lo ocupa (aquí no hay dos
    actividades del mismo paralelo en un bloque, así que las dos cuentas coinciden)."""
    for tabla in (None, TABLA):
        rec = construir_recursos(_grilla(), cat, None, tabla)
        por_profesor: dict[str, int] = {}
        for clave, paralelos in rec["profesorEnBloque"].items():
            nombre = clave.split("|", 1)[1]
            por_profesor[nombre] = por_profesor.get(nombre, 0) + len(paralelos)
        carga = {f["profesor"].upper(): f["bloques"] for f in carga_profesores(cat, None, tabla, horas_por_bloque=1)}
        assert carga == por_profesor


def test_caso_8_no_muta_ni_depende_del_orden_de_llamada(cat: dict[str, Any]) -> None:
    antes_cat, antes_tabla = copy.deepcopy(cat), copy.deepcopy(TABLA)
    primera = carga_profesores(cat, None, TABLA, horas_por_bloque=1.5)
    assert cat == antes_cat and TABLA == antes_tabla
    assert carga_profesores(cat, None, TABLA, horas_por_bloque=1.5) == primera


def test_caso_9_grilla_vacia() -> None:
    cat = construir_catalogo(grilla_minima({}), config_por_defecto())
    assert carga_profesores(cat, horas_por_bloque=1.5) == []


def test_revision_textos_distintos_y_compartida_por_tabla() -> None:
    """Revisión de la RC6 (SPEC, «Revisión», R1): propuesta 3 y «compartida suma completa».

    HHH8008-01, sin taller, con dos clases de cátedra y textos distintos («ANA» y «BETO»):
    deducida, cada bloque suma solo al profesor de su clase (1 y 1). Si la tabla de la RC5
    nombra a los tres en la cátedra, la actividad es compartida y los dos bloques suman
    completos a cada uno (2, 2 y 2; con 1,5 horas por bloque, 3 horas cada uno, sin dividir).
    """
    grilla = grilla_minima({(3, 0): ["HHH8008-1", "CATEDRA", "ANA"], (4, 1): ["HHH8008-1", "CATEDRA", "BETO"]})
    cat = construir_catalogo(grilla, config_por_defecto())
    assert carga_profesores(cat, horas_por_bloque=1.5) == [
        _f("ANA", 1, 0, 0, 1.5, "HHH8008-01"),
        _f("BETO", 1, 0, 0, 1.5, "HHH8008-01"),
    ]
    tabla = {"HHH8008-01": {"CATEDRA": {"profesores": ["ANA", "BETO", "ELISA"], "origen": "editada"}}}
    assert carga_profesores(cat, None, tabla, horas_por_bloque=1.5) == [
        _f("ANA", 2, 0, 0, 3.0, "HHH8008-01"),
        _f("BETO", 2, 0, 0, 3.0, "HHH8008-01"),
        _f("ELISA", 2, 0, 0, 3.0, "HHH8008-01"),
    ]
