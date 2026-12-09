"""Paridad de recursos, conflictos de profesor (R-MOV-06) y salas libres (R-MOV-07, G-12)."""

from typing import Any

import pytest

from motor.dominio.catalogo import construir_catalogo
from motor.dominio.modelo import DatosSemestre
from motor.dominio.recursos import (
    Recursos,
    conflictos,
    construir_recursos,
    nombre_comparable,
    profesores_de_clase,
    puede_en_bloque,
)
from motor.dominio.salas import SalaLibre, salas_libres
from tests.escenario_neutro import datos_y_config
from tests.paridad import escenario, esperados

ESC_B = escenario("escenario-prueba-B")
REPLICA = next(v for v in esperados("variantes-B")["variantes"] if v["nombre"] == "replica")
CASOS = [("B", ESC_B, esperados("escenario-B")), ("replica", REPLICA["escenario"], REPLICA)]


def _recursos(esc: dict[str, Any]) -> tuple[DatosSemestre, Recursos]:
    datos, config = datos_y_config(esc)
    return datos, construir_recursos(datos, construir_catalogo(datos, config))


def _recursos_como_js(rec: Recursos) -> dict[str, Any]:
    return {
        "disponibilidad": {str(b): dict.fromkeys(s, True) for b, s in rec.disponibilidad.items()},
        "siglaPorNombre": rec.sigla_por_nombre,
        "nombrePorSigla": rec.nombre_por_sigla,
        "profesorEnBloque": {f"{b}|{n}": ps for (b, n), ps in rec.profesor_en_bloque.items()},
        "conTaller": dict.fromkeys(rec.con_taller, True),
        "tieneDisponibilidad": rec.tiene_disponibilidad,
    }


@pytest.mark.parametrize(("nombre", "esc", "esperado"), CASOS, ids=[c[0] for c in CASOS])
def test_paridad_recursos(nombre: str, esc: dict[str, Any], esperado: dict[str, Any]) -> None:
    assert _recursos_como_js(_recursos(esc)[1]) == esperado["recursos"]


@pytest.mark.parametrize(("nombre", "esc", "esperado"), CASOS, ids=[c[0] for c in CASOS])
def test_paridad_conflictos(nombre: str, esc: dict[str, Any], esperado: dict[str, Any]) -> None:
    rec = _recursos(esc)[1]
    obtenidos = [conflictos(rec, c["paralelo"], c["desde"], c["hasta"]) for c in esperado["conflictos"]]
    assert obtenidos == [c["lista"] for c in esperado["conflictos"]]


def _sala_como_js(s: SalaLibre) -> dict[str, Any]:
    return {"columna": s.columna, "nombre": s.nombre, "capacidad": s.capacidad, "genesis": s.genesis,
            "misma": s.misma, "cabe": s.cabe}


@pytest.mark.parametrize(("nombre", "esc", "esperado"), CASOS, ids=[c[0] for c in CASOS])
def test_paridad_salas_libres(nombre: str, esc: dict[str, Any], esperado: dict[str, Any]) -> None:
    datos = _recursos(esc)[0]
    # En la grilla del código antiguo, la sala cuya columna «Curso» es c (0-based) tiene columna_planilla c + 1.
    por_columna = {s.columna_planilla - 1: s.nombre for s in datos.salas}
    for caso in esperado["salasLibres"]:
        origen = por_columna.get(caso["columnaOrigen"])
        obtenido = [_sala_como_js(s) for s in salas_libres(datos, caso["idBloque"], origen, caso["estudiantes"])]
        assert obtenido == caso["lista"], caso


def test_g12_salas_libres_del_handoff() -> None:
    """Ju 7 - 8 con 25 alumnos y sin sala de origen: S2 y S1 caben (de la más justa a la más holgada); S3 no."""
    datos = _recursos(ESC_B)[0]
    caso = ESC_B["esperados_handoff"]["G-12"]["salasLibres"]
    obtenido = [{"nombre": s.nombre, "cabe": s.cabe} for s in salas_libres(datos, caso["idBloque"], None,
                                                                          caso["estudiantes"])]
    assert obtenido == caso["esperado"]


@pytest.mark.parametrize(("celda", "actividad", "con_taller", "esperado"), [
    ("ANA, BETO", "CATEDRA", False, ["ANA", "BETO"]),
    ("ANA, BETO", "CATEDRA", True, ["ANA"]),
    ("ANA, BETO", "TALLER", True, ["BETO"]),
    ("ANA", "TALLER", True, ["ANA"]),
    ("ANA", "AYUDANTIA", False, []),
    ("()", "CATEDRA", False, []),
    (" , ANA, (), ", "LABORATORIO", False, ["ANA"]),
])
def test_profesores_de_clase(celda: str, actividad: str, con_taller: bool, esperado: list[str]) -> None:
    assert profesores_de_clase(celda, actividad, con_taller) == esperado


def test_nombre_comparable_conserva_la_enie() -> None:
    assert nombre_comparable("María  GónzaléZ ") == "MARIA GONZALEZ"
    assert nombre_comparable("Mónica  Ñúñez") == "MONICA ÑUÑEZ"


def test_sin_datos_de_disponibilidad_no_se_revisa() -> None:
    datos, config = datos_y_config({**ESC_B, "disponibilidad": None})
    rec = construir_recursos(datos, construir_catalogo(datos, config))
    assert rec.tiene_disponibilidad is False
    assert puede_en_bloque(rec, "EVA", 0) is None
    assert all("disponible" not in m for p in rec.entradas_por_paralelo for b in range(35)
               for m in conflictos(rec, p, rec.entradas_por_paralelo[p][0].bloque, b))
