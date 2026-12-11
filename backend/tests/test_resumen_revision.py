"""Revisión de la Sesión 8 (specs/resumen/SPEC.md, «Revisión», H1 a H5).

Cada prueba falló antes de su corrección, salvo las de H2 y H4, que fijan un
comportamiento que ya era el de V8 14.6 o el decidido en la Sesión 7.
"""

from __future__ import annotations

import math

import pytest
from apoyo import a_js, json_js

from motor.resumen import armar_resumen, bloques_texto, choques_principales, texto_resumen

_EST = {"conCarga": 9, "totChoques": 1, "totVentanaCruda": 11, "histChoques": {"0": 8, "1": 1}}


# --- H1: orden total de peores con cursos que no son texto ---


def _catalogo(cursos):
    cp = {}
    for c in cursos:
        k = c if isinstance(c, str) else json_js(c)
        cp[k] = [k + "-1", k + "-2"]
    return {"asignaturas": cursos, "cursoParalelos": cp, "bloquesPorParalelo": {}}


def test_h1_peores_con_cursos_numericos_y_64_o_mas_lanza():
    """``x.curso < y.curso`` entre un número y un texto no es un orden: con 64 o más
    asignaturas ``sorted`` no da lo mismo que V8, así que se lanza en vez de diferir."""
    cursos = [str(i) for i in range(1, 99, 3)] + [i + 0.5 for i in range(1, 99, 3)]
    assert len(cursos) >= 64
    cat = _catalogo(cursos)
    oc = {p[0]: 2 for p in cat["cursoParalelos"].values()}
    with pytest.raises(NotImplementedError):
        armar_resumen(cat, oc, _EST, 1, True, 1000)


def test_h1_cursos_de_texto_siguen_con_orden_total():
    cursos = [f"S{i:03d}" for i in range(70)]
    cat = _catalogo(cursos)
    oc = {cat["cursoParalelos"][c][0]: i % 5 for i, c in enumerate(cursos)}
    res = armar_resumen(cat, oc, _EST, 1, True, 1000)
    assert [p["curso"] for p in res["peores"]][:3] == ["S004", "S009", "S014"]  # σ 2, por nombre


# --- H2: bloques NaN seguidos de una clave numérica que no es índice ---


def test_h2_bloques_nan_y_clave_no_indice_valor_escrito():
    """``"03"`` no es índice: el ``for…in`` lo deja tras el ``NaN`` y el orden depende de V8.

    Valor de V8 14.6 (``ordenar_v8``, H8 de catalogo-grilla) escrito; Node 22.17
    (V8 12.4) da ``[5, 20, NaN, 3]`` porque la corrida inicial abarca todo.
    """
    bp = {"A-01": [5, 20, "x", "03"], "B-01": [5, 20, "x", "03"]}
    res = choques_principales([["A-01", "B-01"]], bp, 10)
    ids = [x["idBloque"] for x in res[0]["bloques"]]
    assert ids[:3] == [3, 5, 20] and math.isnan(ids[3])
    assert bloques_texto(res[0]) == "Lu 7 - 8, Lu 11 - 12, Mi 13 - 14, undefined undefined"


# --- H3: textos con una clave ausente (undefined) ---


def test_h3_texto_con_claves_ausentes_igual_a_node(legacy_js):
    res = {"busquedaLocal": True, "alumnos": 3, "peores": [{"desviacion": 1, "paralelos": []}],
           "choquesTop": [{"alumnos": 2, "bloques": [{"bloque": "Lu 1 - 2"}]}]}
    esperado = legacy_js(f"m.pfTextoResumen_({a_js(res)})")
    assert "undefined asignaturas" in esperado and "undefined con undefined" in esperado
    assert texto_resumen(res) == esperado


# --- H4: un paralelo del prototipo en la fotografía (decisión de la Sesión 7) ---


def test_h4_paralelo_del_prototipo_lanza():
    """JS lee ``bloquesPorParalelo["constructor"]`` (una función de largo 1) y da ``[]``;
    el motor lanza ``NotImplementedError``, como ``_bloques`` desde la Sesión 7. Inalcanzable."""
    for p in ("constructor", "__proto__"):
        with pytest.raises(NotImplementedError):
            choques_principales([["A-01", p]], {"A-01": [1]}, 10)


# --- H5: veracidad de conCarga antes de convertirla ---


@pytest.mark.parametrize("con_carga", ["0", " 0 ", "x", "-0", 0, "", None, "3"])
def test_h5_con_carga_texto_igual_a_node(legacy_js, con_carga):
    """``estado.conCarga ? … : 0`` mira el valor crudo: el texto «0» es verdadero en JS."""
    cat = {"asignaturas": [], "cursoParalelos": {}, "bloquesPorParalelo": {}}
    for h in (0, 2):
        est = {"conCarga": con_carga, "totChoques": 0, "totVentanaCruda": 3, "histChoques": {"0": h}}
        js = legacy_js(f"""(function () {{
          var r = m.pfArmarResumen_({a_js(cat)}, {{}}, {a_js(est)}, 1, true, 8);
          return [r.porcentajeConChoque, r.ventanasPorAlumno].map(String);
        }})()""")
        res = armar_resumen(cat, {}, est, 1, True, 8)
        py = [_texto_numero(res["porcentajeConChoque"]), _texto_numero(res["ventanasPorAlumno"])]
        assert py == js, (con_carga, h)


def _texto_numero(x):
    """``String(x)`` para comparar NaN, ±∞ y −0 (JSON los pierde)."""
    if isinstance(x, float) and math.isnan(x):
        return "NaN"
    if isinstance(x, float) and math.isinf(x):
        return "Infinity" if x > 0 else "-Infinity"
    return json_js(x if x != 0 else 0)
