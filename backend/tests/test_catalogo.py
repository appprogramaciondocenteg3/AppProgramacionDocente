"""Paridad del catálogo y de los cursos por alumno (R-CAT-01 a R-CAT-04, R-NOR-02)."""

from typing import Any

import pytest

from motor.dominio.catalogo import Catalogo, construir_catalogo, cursos_por_alumno
from motor.dominio.semana import etiqueta_bloque, id_bloque
from tests.escenario_neutro import datos_y_config
from tests.paridad import escenario, esperados

ESC_B = escenario("escenario-prueba-B")
VARIANTES = esperados("variantes-B")["variantes"]


def _como_legacy(cat: Catalogo) -> dict[str, Any]:
    """El catálogo en la forma de ``catalogoSimple`` de tools/paridad/esperados.mjs."""
    return {
        "asignaturas": cat.asignaturas,
        "paralelos": cat.paralelos,
        "bloquesPorParalelo": cat.bloques_por_paralelo,
        "cursoParalelos": cat.asignatura_paralelos,
        "excluidas": [{"paralelo": e.paralelo, "texto": e.texto, "curso": e.asignatura, "bloque": e.bloque,
                       "motivo": e.motivo} for e in cat.excluidas],
        "entradas": [{"paralelo": e.paralelo, "bloque": e.bloque, "actividad": e.actividad, "profesor": e.profesor,
                      "sala": e.sala, "replica": e.replica} for e in cat.entradas],
    }


def _esperado(cat: dict[str, Any]) -> dict[str, Any]:
    """Quita de las excluidas la fila y la columna de la grilla, que el dominio nuevo no conoce."""
    salida = dict(cat)
    salida["excluidas"] = [{k: v for k, v in e.items() if k not in ("fila", "columna")} for e in cat["excluidas"]]
    return salida


def _comparar(obtenido: Catalogo, esperado: dict[str, Any]) -> None:
    o, e = _como_legacy(obtenido), _esperado(esperado)
    assert o == e
    # El orden de las claves también es el del código antiguo (orden de inserción de los objetos de JS).
    assert list(o["bloquesPorParalelo"]) == list(e["bloquesPorParalelo"])
    assert list(o["cursoParalelos"]) == list(e["cursoParalelos"])


def test_paridad_catalogo_escenario_b() -> None:
    datos, config = datos_y_config(ESC_B)
    _comparar(construir_catalogo(datos, config), esperados("escenario-B")["catalogo"])


def test_paridad_cursos_por_alumno_escenario_b() -> None:
    datos, config = datos_y_config(ESC_B)
    cat = construir_catalogo(datos, config)
    esperado = esperados("escenario-B")["conMejoraLocal"]["cursosPorAlumno"]
    assert cursos_por_alumno(datos.prediccion, cat, config) == esperado


@pytest.mark.parametrize("variante", VARIANTES, ids=[v["nombre"] for v in VARIANTES])
def test_paridad_catalogo_variantes(variante: dict[str, Any]) -> None:
    datos, config = datos_y_config(variante["escenario"])
    cat = construir_catalogo(datos, config)
    _comparar(cat, variante["catalogo"])
    assert cursos_por_alumno(datos.prediccion, cat, config) == variante["cursosPorAlumno"]


def test_orden_explicito_no_depende_del_orden_de_las_filas_de_entrada() -> None:
    """R-CAT-03 sale de fila_planilla y columna_planilla, no del orden en que llegan las clases."""
    datos, config = datos_y_config(ESC_B)
    invertido = datos_y_config({**ESC_B, "clases": ESC_B["clases"][::-1], "salas": ESC_B["salas"][::-1],
                                "bloques": ESC_B["bloques"][::-1]})[0]
    assert construir_catalogo(invertido, config) == construir_catalogo(datos, config)


@pytest.mark.parametrize(("etiqueta", "id_"), [
    ("Lu 1 - 2", 0), ("Ju 7 - 8", 24), ("Vi 13 - 14", 34), ("ju 7-8", 24), ("Ju  7 -  8", 24), (" Mi 5 - 6 ", 16),
    ("Sa 1 - 2", None), ("Lu 15 - 16", None), ("", None), (None, None),
])
def test_id_bloque(etiqueta: str | None, id_: int | None) -> None:
    assert id_bloque(etiqueta) == id_


def test_etiquetas_de_los_35_bloques() -> None:
    assert [id_bloque(etiqueta_bloque(i)) for i in range(35)] == list(range(35))
