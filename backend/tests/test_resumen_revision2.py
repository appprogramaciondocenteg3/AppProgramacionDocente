"""Segunda revisión de la Sesión 8 (specs/resumen/SPEC.md, «Segunda revisión», R2-H1 a R2-H4).

Las de R2-H1 a R2-H4 fallaban antes de su corrección, salvo algunos casos de las listas
que ya coincidían y quedan como ancla. Las de R2-H5 hacen fallar 4 mutaciones que antes
sobrevivían. Las que comparan en vivo con Node solo usan
casos con un resultado definido por el estándar (comparadores que son un orden), así
que no dependen de la versión de V8 (H8 de catalogo-grilla).
"""

from __future__ import annotations

import json
import random

import pytest
from apoyo import json_js

from motor.objeto_js import ordenar_v8
from motor.resumen import armar_resumen, choques_principales, texto_resumen

_EST = {"conCarga": 9, "totChoques": 1, "totVentanaCruda": 11, "histChoques": {"0": 8, "1": 1}}
_CAT_VACIO = {"asignaturas": [], "cursoParalelos": {}, "bloquesPorParalelo": {}}


def a_js(x):
    """Como ``apoyo.a_js``, pero con ``\\uXXXX``: un sustituto suelto no se puede escribir en UTF-8."""
    return json.dumps(x)


def _catalogo(cursos):
    cp = {}
    for c in cursos:
        k = c if isinstance(c, str) else json_js(c)
        cp[k] = [k + "-1", k + "-2"]
    return {"asignaturas": cursos, "cursoParalelos": cp, "bloquesPorParalelo": {}}


# --- R2-H1: la condición de total=True era más estricta y más laxa de lo debido ---


def test_r2h1_cursos_numericos_64_o_mas_igual_a_node(legacy_js):
    """Cursos numéricos distintos: ``x.curso < y.curso`` compara números y es un orden.

    Antes lanzaba ``NotImplementedError`` (solo aceptaba cursos de texto). Es un orden,
    así que cualquier versión de V8 da lo mismo y se compara en vivo.
    """
    rnd = random.Random(3)
    cursos = list(range(1, 100)) + [0.5, -3, 2.5]
    rnd.shuffle(cursos)
    cat = _catalogo(cursos)
    oc = {v[0]: rnd.randrange(3) * 2 for v in cat["cursoParalelos"].values()}
    res = armar_resumen(cat, oc, _EST, 1, True, 1000)
    js = legacy_js(f"m.pfArmarResumen_({a_js(cat)}, {a_js(oc)}, {a_js(_EST)}, 1, true, 1000).peores")
    assert json_js(res["peores"]) == json_js(js)


def test_r2h1_cursos_iguales_en_utf16_lanza():
    """Dos textos de Python distintos con las mismas unidades UTF-16 (un par de sustitutos
    sueltos y el carácter que forman) son el mismo texto en JS: el comparador no es un
    orden. Antes se declaraba ``total=True`` porque ``set`` los veía distintos."""
    cursos = [f"S{i:03d}" for i in range(70)] + [chr(0xD83D) + chr(0xDE00), "\U0001F600"]
    cat = _catalogo(cursos)
    oc = {v[0]: 2 for v in cat["cursoParalelos"].values()}
    with pytest.raises(NotImplementedError):
        armar_resumen(cat, oc, _EST, 1, True, 1000)


# --- R2-H2: histChoques[0] con un histograma que no es un dict ---


@pytest.mark.parametrize("hist", [[8, 1], [], "80", "", "\U0001F600", 5, True, {0: "3"}])
def test_r2h2_hist_choques_que_no_es_dict_igual_a_node(legacy_js, hist):
    """``estado.histChoques[0]``: una lista da su primer elemento y un texto su primera
    letra (UTF-16); un número no tiene índices. Antes, ``.items()`` lanzaba."""
    est = {"conCarga": 9, "totChoques": 1, "totVentanaCruda": 11, "histChoques": hist}
    res = armar_resumen(_CAT_VACIO, {}, est, 1, True, 8)
    js = legacy_js(f"m.pfArmarResumen_({a_js(_CAT_VACIO)}, {{}}, {a_js(est)}, 1, true, 8)")
    assert json_js(res) == json_js(js)


def test_r2h2_hist_choques_null_lanza_como_js(legacy_js):
    est = {"conCarga": 9, "totChoques": 1, "totVentanaCruda": 11, "histChoques": None}
    assert legacy_js(f"""(function () {{
      try {{ m.pfArmarResumen_({a_js(_CAT_VACIO)}, {{}}, {a_js(est)}, 1, true, 8); return "ok"; }}
      catch (e) {{ return e.constructor.name; }} }})()""") == "TypeError"
    with pytest.raises(TypeError):
        armar_resumen(_CAT_VACIO, {}, est, 1, True, 8)


# --- R2-H3: enteros de más de 2**53 ---


@pytest.mark.parametrize("con_carga, sin_choque, replicas", [
    (2**53, -1, 1),            # 100 · (2⁵³ + 1): JS redondea antes de multiplicar
    (2**53 - 1, -2, 1),
    (9, 8, 2**53 + 1),         # la salida replicas es el double de JS
    (10**16 + 1, 3, 3),
])
def test_r2h3_enteros_grandes_igual_a_node(legacy_js, con_carga, sin_choque, replicas):
    est = {"conCarga": con_carga, "totChoques": 2**53 + 3, "totVentanaCruda": 2**53 + 5,
           "histChoques": {"0": sin_choque}}
    res = armar_resumen(_CAT_VACIO, {}, est, replicas, True, 8)
    js = legacy_js(f"m.pfArmarResumen_({a_js(_CAT_VACIO)}, {{}}, {a_js(est)}, {replicas}, true, 8)")
    assert json_js(res) == json_js(js)


# --- R2-H4: la fotografía y sus filas se recorren con length, como arreglos de JS ---


_BP = {"A-01": [1, 3], "B-01": [1], "C-01": [3], "\ud83d": [2], "\ude00": [2]}


@pytest.mark.parametrize("foto", [
    "\U0001F600ab",                                              # filas de 1 unidad UTF-16
    5, True,                                                     # sin length: nada
    [{"0": "A-01", "1": "B-01", "length": 2}],                   # fila «array-like»
    [{"0": "A-01", "1": "B-01", "2": "C-01", "length": "3"}],    # length de texto
    [{"0": "A-01", "1": "B-01", "length": 1.5}],                 # 1,5 < 2: se salta
    [{"0": "A-01", "1": "B-01", "2": "C-01", "length": 2.5}],    # k < 2,5: 3 elementos
    [{"0": "A-01", "1": "C-01", "length": 1.5}, ["A-01", "B-01"]],
    [{"0": "A-01", "1": "B-01", "length": "x"}],                 # NaN: no se salta ni recorre
    [{"0": "A-01", "1": "B-01"}],                                # sin length
    {"0": ["A-01", "B-01"], "1": ["A-01", "C-01"], "length": 2},  # la fotografía misma
])
def test_r2h4_fotografia_y_filas_como_arreglos_de_js(legacy_js, foto):
    py = choques_principales(foto, _BP, 10)
    js = legacy_js(f"m.pfChoquesPrincipales_({a_js(foto)}, {a_js(_BP)}, 10)")
    assert json_js(py) == json_js(js)


def test_r2h4_fotografia_texto_en_el_resumen_igual_a_node(legacy_js):
    cat = {"asignaturas": [], "cursoParalelos": {}, "bloquesPorParalelo": _BP}
    res = armar_resumen(cat, {}, _EST, 1, True, 8, "\U0001F600")
    js = legacy_js(f"m.pfArmarResumen_({a_js(cat)}, {{}}, {a_js(_EST)}, 1, true, 8, {a_js(chr(0x1F600))})")
    assert json_js(res) == json_js(js) and res["choquesTop"] == []


def test_r2h4_bloques_array_like_igual_a_node(legacy_js):
    bp = {"A-01": {"0": 4, "1": 9, "length": 2}, "B-01": [9, 4]}
    py = choques_principales([["A-01", "B-01"]], bp, 10)
    js = legacy_js(f"m.pfChoquesPrincipales_({a_js([['A-01', 'B-01']])}, {a_js(bp)}, 10)")
    assert json_js(py) == json_js(js) and len(py[0]["bloques"]) == 2


def test_r2h4_hueco_en_un_array_like_lanza():
    """Un índice que falta es ``undefined`` en JS (clave «undefined», `sort()` lo deja al
    final). Inalcanzable desde la fotografía: el motor lanza en vez de inventarlo."""
    with pytest.raises(NotImplementedError):
        choques_principales([{"0": "A-01", "2": "B-01", "length": 3}], _BP, 10)
    with pytest.raises(TypeError):
        choques_principales(None, _BP, 10)


# --- R2-H5: huecos de pruebas que dejaron vivas 4 de las 16 mutaciones ---


def test_r2h5_desempates_por_unidades_utf16_igual_a_node(legacy_js):
    """``x.curso < y.curso`` y ``p.a < q.a`` comparan unidades UTF-16: «😀X» (D83D) va
    antes que «ＡB» (FF21) y que U+FFFF, al revés que por puntos de código. Empates en σ
    y en alumnos, así que deciden los nombres."""
    cursos = ["\uff21B", "\U0001F600X", "ab", "\uffff"]
    cat = _catalogo(cursos)
    cat["bloquesPorParalelo"] = {p: [4] for ps in cat["cursoParalelos"].values() for p in ps}
    oc = {ps[0]: 2 for ps in cat["cursoParalelos"].values()}
    foto = [["\uff21B-1", "\uffff-1"], ["\U0001F600X-1", "\uffff-2"]]
    res = armar_resumen(cat, oc, _EST, 1, True, 8, foto)
    js = legacy_js(f"m.pfArmarResumen_({a_js(cat)}, {a_js(oc)}, {a_js(_EST)}, 1, true, 8, {a_js(foto)})")
    assert [p["curso"] for p in res["peores"]] == ["ab", "\U0001F600X", "\uff21B", "\uffff"]
    assert [p["a"] for p in res["choquesTop"]] == ["\U0001F600X-1", "\uff21B-1"]
    assert json_js(res) == json_js(js)


@pytest.mark.parametrize("servicio", ["x", 0, "", 1, None])
def test_r2h5_ambos_de_servicio_con_veracidad_de_js(legacy_js, servicio):
    res = {"busquedaLocal": True, "alumnos": 1, "asignaturasConVarios": 0, "peores": [],
           "choquesTop": [{"a": "A", "b": "B", "alumnos": 1, "servicio": servicio, "bloques": []}]}
    assert texto_resumen(res) == legacy_js(f"m.pfTextoResumen_({a_js(res)})")


def test_r2h5_ordenar_v8_estable_con_empate_al_inicio_igual_a_node(legacy_js):
    """Una corrida inicial con los dos primeros iguales es subiente: invertirla rompería
    la estabilidad. Es un orden (con empates): el estándar fija el resultado."""
    for n in (8, 12, 40, 70):
        valores = [{"k": 5, "i": 0}, {"k": 5, "i": 1}] + [{"k": (7 * j) % 4, "i": j} for j in range(2, n)]
        py = ordenar_v8(valores, lambda x, y: x["k"] - y["k"])
        js = legacy_js(f"{a_js(valores)}.sort(function (x, y) {{ return x.k - y.k; }})")
        assert [v["i"] for v in py] == [v["i"] for v in js], n
