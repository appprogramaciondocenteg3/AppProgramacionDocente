"""Fotografía con valores «array-like» de JS (pendiente R2-H4, cerrado el 2026-12-11).

El original recorre con ``for (k = 0; k < x.length; k++)`` y lee ``fila[1]`` directo,
así que un dict con ``length`` (o con clave ``"1"``) cuenta. Ver specs/fotografia/SPEC.md,
«Pendiente R2-H4». Los casos en vivo fallaban antes de la corrección (12 en total), salvo
los marcados como ancla. Todos son inalcanzables desde el catálogo y no cambian G-04,
G-05 ni G-08. Ningún caso depende de la versión de V8.
"""

from __future__ import annotations

import json

import pytest
from apoyo import json_js

from motor.azar import mulberry32
from motor.config import config_por_defecto
from motor.fotografia import (asignar_alumno, codificar_fotografia, construir_fotografia, cursos_por_alumno,
                              estimaciones_por_fila)
from motor.objeto_js import indice_js, largo_valor_js, recorrer_js

_SET_JS = '{setAsignaturas: {"MAT1001": true, "FIS1002": true}}'
_SET = {"setAsignaturas": {"MAT1001": True, "FIS1002": True}}
_CP = {"A": ["A-01", "A-02"], "B": ["B-01"]}


def a_js(x):
    return json.dumps(x)


# --- Ayudantes comunes (objeto_js) ---


@pytest.mark.parametrize("x, esperado", [
    ([1, 2], [1, 2]),
    ("a\U0001F600", ["a", "\ud83d", "\ude00"]),
    ({"0": "x", "1": "y", "length": 2}, ["x", "y"]),
    ({0: "x", "length": "1"}, ["x"]),
    ({"0": "x", "1": "y", "2": "z", "length": 2.5}, ["x", "y", "z"]),
    ({"0": "x", "length": "no"}, []),
    ({"0": "x"}, []),
    (5, []),
    (True, []),
])
def test_recorrer_js(x, esperado):
    assert recorrer_js(x) == esperado


def test_recorrer_js_null_y_huecos():
    with pytest.raises(TypeError):
        recorrer_js(None)
    with pytest.raises(NotImplementedError):
        recorrer_js({"0": "x", "2": "z", "length": 3})
    assert largo_valor_js({"length": "3"}) == 3


@pytest.mark.parametrize("x, i, esperado", [
    ({"1": "MAT1001"}, 1, "MAT1001"),
    ({1: "MAT1001", "length": 0}, 1, "MAT1001"),
    (["a"], 1, None),
    ("ab", 1, "b"),
    (5, 1, None),
    ({"0": 8}, 0, 8),
])
def test_indice_js(x, i, esperado):
    assert indice_js(x, i) == esperado


def test_indice_js_null_lanza():
    with pytest.raises(TypeError):
        indice_js(None, 0)


# --- pfCursosPorAlumno_ ---


@pytest.mark.parametrize("fila", [
    {"1": "MAT1001"},
    {"0": "x", "1": "MAT1001", "length": 2},
    "xMAT1001",  # ancla
    5,  # ancla
    ["a", "MAT1001,FIS1002"],  # ancla
])
def test_cursos_fila_igual_a_node(legacy_js, fila):
    py = cursos_por_alumno([[], fila], _SET)
    assert json_js(py) == json_js(legacy_js(f"m.pfCursosPorAlumno_([[], {a_js(fila)}], {_SET_JS})"))


@pytest.mark.parametrize("datos", [{"0": [], "1": ["a", "MAT1001"], "length": 2}, "ab"])
def test_cursos_datos_igual_a_node(legacy_js, datos):
    py = cursos_por_alumno(datos, _SET)
    assert json_js(py) == json_js(legacy_js(f"m.pfCursosPorAlumno_({a_js(datos)}, {_SET_JS})"))


# --- pfAsignarAlumno_ y pfConstruirFotografia_ ---


@pytest.mark.parametrize("crudos, bpp", [
    ({"0": "A", "1": "B", "length": 2}, {"A-01": [1], "A-02": [2], "B-01": [1]}),
    (["A", "B"], {"A-01": {"0": 1, "length": 1}, "A-02": [2], "B-01": [1]}),
    (["A", "B"], {"A-01": {"0": 1}, "A-02": [2], "B-01": [1]}),  # ancla: sin length no hay bloques
])
@pytest.mark.parametrize("local", [False, True])
def test_asignar_array_like_igual_a_node(legacy_js, crudos, bpp, local):
    cfg = dict(config_por_defecto(), usarBusquedaLocal=local)
    oc: dict = {}
    py = [asignar_alumno(crudos, _CP, bpp, oc, cfg, mulberry32(1)), oc]
    js = legacy_js(
        f"(function () {{ var o = {{}}; var r = m.pfAsignarAlumno_({a_js(crudos)}, {a_js(_CP)}, {a_js(bpp)}, "
        f"o, {a_js(cfg)}, m.pfRandom_(1)); return [r, o]; }})()")
    assert json_js(py) == json_js(js)


@pytest.mark.parametrize("largo", [1, "0"])
def test_curso_paralelos_dict_con_length_lanza_como_js(legacy_js, largo):
    """``cursoParalelos[c].length`` verdadero (también el texto ``"0"``) pasa el filtro y
    ``.slice()`` lanza ``TypeError`` en JS."""
    cp = {"A": {"0": "A-01", "length": largo}}
    js = legacy_js(
        f"(function () {{ try {{ m.pfAsignarAlumno_(['A'], {a_js(cp)}, {{}}, {{}}, {{}}, m.pfRandom_(1)); "
        "return 'sin error'; } catch (e) { return e.constructor.name; } })()")
    assert js == "TypeError"
    with pytest.raises(TypeError):
        asignar_alumno(["A"], cp, {}, {}, {}, mulberry32(1))


def test_curso_paralelos_dict_con_length_0_se_salta():
    assert asignar_alumno(["A"], {"A": {"0": "A-01", "length": 0}}, {}, {}, {}, mulberry32(1)) == []


@pytest.mark.parametrize("cpa", [{"0": ["A"], "1": ["A"], "length": 2}, "AA"])
def test_construir_fotografia_array_like_igual_a_node(legacy_js, cpa):
    cat = {"paralelos": ["A-01", "A-02"], "cursoParalelos": {"A": ["A-01", "A-02"]},
           "bloquesPorParalelo": {"A-01": [1], "A-02": [2]}}
    py = construir_fotografia(cpa, cat)
    assert json_js(py) == json_js(legacy_js(f"m.pfConstruirFotografia_({a_js(cpa)}, {a_js(cat)})"))


# --- PF1 y estimación por fila ---


@pytest.mark.parametrize("foto", [
    {"0": ["A-01"], "1": ["B-01", "A-01"], "length": 2},
    [{"0": "A-01", "length": 1}, "B-01"],
    ["\U0001F600"],  # ancla
    [5, True, {"0": "x"}],  # ancla
])
def test_pf1_array_like_igual_a_node(legacy_js, foto):
    assert codificar_fotografia(foto) == legacy_js(f"m.pfCodificarFotografia_({a_js(foto)})")


@pytest.mark.parametrize("largo", ["2", 1.5, True])
def test_pf1_fotografia_con_length_no_entero_lanza(largo):
    """``new Array("2")`` es ``["2"]`` y ``new Array(1.5)`` lanza ``RangeError``: el motor no lo inventa."""
    with pytest.raises(NotImplementedError):
        codificar_fotografia({"0": ["A-01"], "1": ["B-01"], "length": largo})


@pytest.mark.parametrize("hoja", [{"0": "ICD1341-1", "length": 1}, "ab"])
def test_estimaciones_array_like_igual_a_node(legacy_js, hoja):
    oc = {"ICD1341-01": 40, "A": 1}
    py = estimaciones_por_fila(hoja, oc, 20)
    assert json_js(py) == json_js(legacy_js(f"m.pfEstimacionesPorFila_({a_js(hoja)}, {a_js(oc)}, 20)"))
