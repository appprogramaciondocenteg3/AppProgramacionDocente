"""Paridad de ventanas, choques y distribución → motor.metricas. HANDOFF §4.3 R-MET-01…03, §5.3.

pfVentanaDeConteos_ (l. 562), pfBloquesDesdeConteos_ (l. 568), pfVentana_ (l. 628),
pfVentanaCruda_ (l. 657), pfVentanaDia_ (l. 686), pfUmbralVentana_ (l. 708),
pfPenalizarVentana_ (l. 712), pfBloquesDeAlumno_ (l. 716), pfChoques_ (l. 726),
pfMetricasAlumno_ (l. 736), pfEstadoDesdeFotografia_ (l. 750), pfDistribucion_ (l. 834).
Las comparaciones en vivo miran el JSON con orden (``json_js``). Los casos con ``NaN``
en un ``sort`` dependen de la versión de V8: van escritos (H8, SPEC catalogo-grilla).
"""

from __future__ import annotations

import json
import math

import pytest
from apoyo import json_js

from motor.azar import mulberry32
from motor.catalogo import ceros
from motor.constantes import BLOQUES_POR_DIA, TOTAL_BLOQUES, TOTAL_DIAS
from motor.metricas import (
    bloques_de_alumno,
    bloques_desde_conteos,
    choques,
    distribucion,
    estado_desde_fotografia,
    metricas_alumno,
    penalizar_ventana,
    umbral_ventana,
    ventana,
    ventana_cruda,
    ventana_de_conteos,
    ventana_dia,
)

NAN = math.nan
INF = math.inf

# --- G-02 y asertos de runTestsPF ---


def test_g02(esperado):
    g = esperado("G-02")
    v = g["entradas"]["ventanaIdeal"]
    for fila in g["resultado"]:
        b = fila["bloques"]
        assert ventana_cruda(b) == fila["cruda"]
        assert ventana(b, v) == fila["penalizada"]
        assert choques(b) == fila["choques"]


def test_runtests_ventanas():  # l. 5711-5717
    assert ventana([0, 1], 4) == 0
    assert ventana([0, 2], 4) == 1
    assert ventana_cruda([2, 2]) == BLOQUES_POR_DIA
    assert ventana([2, 2], 4) == 4 + (BLOQUES_POR_DIA - 4) ** 2
    assert ventana([0, 4], 4) == 4
    assert ventana([0, 7], 4) == 0
    assert ventana([0, 6], 4) == 4 + (6 - 4) ** 2


def test_runtests_viernes_tarde():  # l. 5722-5723
    assert choques([0, 34]) == 0


def _aleatorios():
    """runTestsPF l. 6020-6031, con las mismas llamadas a mulberry32(99)."""
    rnd = mulberry32(99)
    crudas, dif_ventana = [], 0
    for _ in range(3000):
        nb = 1 + math.floor(rnd() * 9)
        bl = [math.floor(rnd() * TOTAL_BLOQUES) for _ in range(nb)]
        cont = ceros(TOTAL_BLOQUES)
        for x in bl:
            cont[x] += 1
        tot = 0
        for dz in range(TOTAL_DIAS):
            tot += ventana_dia(cont, dz * BLOQUES_POR_DIA)
        crudas.append(tot)
        dif_ventana += tot != ventana_cruda(bl)
    penalizadas, dif_conteos = [], 0
    for _ in range(2000):
        cn = ceros(TOTAL_BLOQUES)
        nz = math.floor(rnd() * 10)
        for _ in range(nz):
            cn[math.floor(rnd() * TOTAL_BLOQUES)] += 1
        rapida = ventana_de_conteos(cn, 4)
        penalizadas.append(rapida)
        dif_conteos += rapida != ventana(bloques_desde_conteos(cn), 4)
    return dif_ventana, dif_conteos, crudas, penalizadas


def test_runtests_aleatorio_igual_a_node(legacy_js):
    dif_ventana, dif_conteos, crudas, penalizadas = _aleatorios()
    assert (dif_ventana, dif_conteos) == (0, 0)  # los dos asertos de runTestsPF
    # Además, las 5 000 cifras son las de Node (misma secuencia de mulberry32).
    js = legacy_js("""(function () {
      var rnd = m.pfRandom_(99), crudas = [], pen = [];
      for (var c = 0; c < 3000; c++) {
        var bl = [], nb = 1 + Math.floor(rnd() * 9);
        for (var z = 0; z < nb; z++) bl.push(Math.floor(rnd() * 35));
        var cont = m.pfCeros_(35); bl.forEach(function (x) { cont[x]++; });
        var tot = 0; for (var d = 0; d < 5; d++) tot += m.pfVentanaDia_(cont, d * 7);
        crudas.push(tot);
      }
      for (var c2 = 0; c2 < 2000; c2++) {
        var cn = m.pfCeros_(35), nz = Math.floor(rnd() * 10);
        for (var y = 0; y < nz; y++) cn[Math.floor(rnd() * 35)]++;
        pen.push(m.pfVentanaDeConteos_(cn, 4));
      }
      return [crudas, pen];
    })()""")
    assert json_js([crudas, penalizadas]) == json_js(js)


# --- casos límite comparados en vivo ---

# Expresiones JS (no JSON: hay NaN, Infinity y -0). Ninguna lista tiene NaN y orden
# dependiente de V8: el NaN solo, o con números ya ordenados, da lo mismo en todo V8.
LISTAS = [
    ("[]", []), ("[5]", [5]), ("[0, 0]", [0, 0]), ("[2, 2, 2]", [2, 2, 2]), ("[3, 3, 4]", [3, 3, 4]),
    ("[0, 6, 0]", [0, 6, 0]), ("[6, 0, 34, 28]", [6, 0, 34, 28]), ("[0, 1, 2, 3, 4, 5, 6]", list(range(7))),
    ("[35, 36, -1, -7, -8, 3]", [35, 36, -1, -7, -8, 3]), ("[1.5, 3]", [1.5, 3]), ("[0.5, 6.5]", [0.5, 6.5]),
    ("[-0, 3, 4]", [-0.0, 3, 4]), ("[Infinity, -Infinity, 2, 5]", [INF, -INF, 2, 5]),
    ("[NaN]", [NAN]), ("[1, 5, NaN]", [1, 5, NAN]), ("[\"5\", 5, 3]", ["5", 5, 3]),
    ("[null, 3]", [None, 3]), ("[1e300, 34]", [1e300, 34]), ("[34, 27, 20, 13, 6]", [34, 27, 20, 13, 6]),
    ("[7, 8, 13, 9, 7, 7]", [7, 8, 13, 9, 7, 7]),
]
IDEALES = [
    ("4", 4), ("\"\"", ""), ("null", None), ("\"4\"", "4"), ("0", 0), ("-1", -1), ("Infinity", INF),
    ("true", True), ("\"Infinity\"", "Infinity"), ("2.5", 2.5), ("\"abc\"", "abc"), ("1", 1), ("NaN", NAN),
]


def test_ventanas_y_choques_igual_a_node(legacy_js):
    js_listas = "[" + ", ".join(e for e, _ in LISTAS) + "]"
    js_ideales = "[" + ", ".join(e for e, _ in IDEALES) + "]"
    js = legacy_js(f"""(function () {{
      var L = {js_listas}, V = {js_ideales};
      return L.map(function (b) {{
        return [m.pfVentanaCruda_(b), m.pfChoques_(b),
                V.map(function (v) {{ return m.pfVentana_(b, v); }})];
      }}).concat([V.map(function (v) {{ return m.pfUmbralVentana_(v); }})]);
    }})()""")
    py = [[ventana_cruda(b), choques(b), [ventana(b, v) for _, v in IDEALES]] for _, b in LISTAS]
    py.append([umbral_ventana(v) for _, v in IDEALES])
    assert json_js(py) == json_js(js)


def test_ventanas_con_nan_fijadas():
    # Node 26.15.0 (V8 14.6). Con NaN en medio, el orden depende de V8 (H8).
    # V8 14.6 deja [3, NaN, 0] igual: el día 0 queda [3, 0] y 0 − 3 − 1 < 0 cobra 7.
    assert ventana_cruda([3, NAN, 0]) == 7
    # [NaN, 2, 0, 6] → [NaN, 0, 2, 6]: día 0 = [0, 2, 6] → 1 + 3 + almuerzo 1.
    assert ventana_cruda([NAN, 2, 0, 6]) == 5
    assert ventana([NAN, 6, 0], 4) == 8  # → [NaN, 0, 6]
    assert choques([NAN, NAN]) == 1  # clave "NaN" en los dos
    assert choques([NAN, 3, NAN, 3]) == 2
    assert choques([5, "5", -0.0, 0, 5.0]) == 3


def test_choques_claves_del_prototipo_igual_a_node(legacy_js):
    # Revisión de la Sesión 6, H1: ``vistos["constructor"]`` es la función heredada
    # (verdadera), así que en JS cada aparición cuenta como choque, también la primera.
    listas = [["constructor"], ["constructor", "constructor"], ["toString", 3, "__proto__", "hasOwnProperty"],
              ["valueOf", "valueOf", 3, 3], [1, "1", 1.0, None, "null"]]
    js = legacy_js(f"{json.dumps(listas)}.map(function (b) {{ return m.pfChoques_(b); }})")
    assert [choques(b) for b in listas] == js


def test_penalizar_entero_grande_como_double(legacy_js):
    # Revisión de la Sesión 6, H2: (total − umbral)² con enteros de Python era exacto;
    # en JS es un double. Inalcanzable desde ventana() (el umbral ya es float).
    casos = [(10**9, 1), (134217729, 0), (2**60, 3)]
    js = legacy_js(f"{json.dumps(casos)}.map(function (c) {{ return m.pfPenalizarVentana_(c[0], c[1]); }})")
    assert [penalizar_ventana(t, u) for t, u in casos] == js


def test_penalizar_igual_a_node(legacy_js):
    casos = [(0, 4), (4, 4), (5, 4), (7, 4), (6.5, 4), (-3, 4), (5, 2.5), (100, 1)]
    js = legacy_js(f"{json.dumps(casos)}.map(function (c) {{ return m.pfPenalizarVentana_(c[0], c[1]); }})")
    assert json_js([penalizar_ventana(t, u) for t, u in casos]) == json_js(js)
    assert math.isnan(penalizar_ventana(NAN, 4))


_SEMANA = [0] * 7 + [1, 0, 0, 0, 0, 0, 1] + [0] * 14 + [2, 0, 0, 0, 0, 0, 0, 1]
CONTEOS = [
    ("[]", []), ("[1]", [1]), ("[2]", [2]), ("[1, 0, 1]", [1, 0, 1]), ("[1, 0, 0, 0, 1]", [1, 0, 0, 0, 1]),
    ("[0, 0, 0, 2, 1]", [0, 0, 0, 2, 1]), ("[3, 0, 0, 0, 0, 0, 1]", [3, 0, 0, 0, 0, 0, 1]),
    ("[1, null, 1]", [1, None, 1]), ("[1, -1, 1]", [1, -1, 1]), ("[1.5, 0, 1]", [1.5, 0, 1]),
    ("[0.5, 0, 0, 0, 0.2]", [0.5, 0, 0, 0, 0.2]), ("[true, 0, 1]", [True, 0, 1]), ("[NaN, 1, 1]", [NAN, 1, 1]),
    ('["2", 0, 1]', ["2", 0, 1]), (json.dumps(_SEMANA), _SEMANA),
]
DESDES = [("0", 0), ("7", 7), ("-1", -1), ("-3", -3), ("2.5", 2.5), ("7.0", 7.0), ("28", 28), ("34", 34), ("40", 40)]


def test_conteos_igual_a_node(legacy_js):
    js = legacy_js(f"""(function () {{
      var C = [{", ".join(e for e, _ in CONTEOS)}], D = [{", ".join(e for e, _ in DESDES)}];
      return C.map(function (c) {{
        return [D.map(function (d) {{ return m.pfVentanaDia_(c, d); }}),
                m.pfVentanaDeConteos_(c, 4), m.pfVentanaDeConteos_(c, ""), m.pfBloquesDesdeConteos_(c)];
      }});
    }})()""")
    py = [[[ventana_dia(c, d) for _, d in DESDES], ventana_de_conteos(c, 4), ventana_de_conteos(c, ""),
           bloques_desde_conteos(c)] for _, c in CONTEOS]
    assert json_js(py) == json_js(js)


def test_conteo_infinito_no_se_reproduce():
    with pytest.raises(NotImplementedError):
        bloques_desde_conteos([INF])
    with pytest.raises(NotImplementedError):
        ventana_dia([INF], 0)


def _o_null(p, f, *args):
    """``p && f(p, …)`` de JS: ``null`` queda ``null``; una lista vacía sí llama a ``f``."""
    return None if p is None else f(p, *args)


def test_alumno_y_estado_igual_a_node(legacy_js):
    bpp = {"A-01": [0, 2], "B-01": [2], "C-01": [6, 34], "D-01": [], "5": [8, 13], "E-01": [1, 4, 5, 9]}
    fotos = [
        [["A-01", "B-01"], ["C-01"], [], None, ["X-99"], ["A-01", "C-01", "E-01"], [5, "D-01"]],
        [],
        [None, []],
        [["A-01", "A-01"], ["E-01", "B-01", "A-01"], ["toString", "valueOf", "__proto__", "A-01"]],
    ]
    js = legacy_js(f"""(function () {{
      var bpp = {json.dumps(bpp)}, fotos = {json.dumps(fotos)};
      return fotos.map(function (f) {{
        return [m.pfEstadoDesdeFotografia_(f, bpp, 4), m.pfEstadoDesdeFotografia_(f, bpp, ""),
                f.map(function (p) {{ return p && m.pfBloquesDeAlumno_(p, bpp); }}),
                f.map(function (p) {{ return p && m.pfMetricasAlumno_(p, bpp, 2); }})];
      }});
    }})()""")
    py = [[estado_desde_fotografia(f, bpp, 4), estado_desde_fotografia(f, bpp, ""),
           [_o_null(p, bloques_de_alumno, bpp) for p in f], [_o_null(p, metricas_alumno, bpp, 2) for p in f]]
          for f in fotos]
    assert json_js(py) == json_js(js)


def test_paralelo_del_prototipo_no_se_reproduce():
    with pytest.raises(NotImplementedError):
        bloques_de_alumno(["constructor"], {})
    assert bloques_de_alumno(["constructor"], {"constructor": [3]}) == [3]  # propio: normal


def test_histograma_con_claves_float():
    est = estado_desde_fotografia([["A"], ["B"], ["A"]], {"A": [0, 0], "B": [1.5, 3]}, 4)
    assert json_js(est["histVentanaCruda"]) == '{"7": 2, "0.5": 1}'
    assert est["histChoques"] == {"0": 1, "1": 2}


# --- distribución ---

HISTOGRAMAS = [
    ({}, 0), ({"0": 7, "4": 1, "7": 1}, 9), ({"0": 7, "4": 1, "7": 1}, 0), ({"0": 7, "4": 1, "7": 1}, 3),
    ({"10": 1, "2": 2, "1": 3}, 6), ({"05": 1, "5": 2, "-0": 4, "0": 5, "1e3": 6, "2.5": 7}, 10),
    ({"3": 1, "1": 2}, -5), ({"1": 1, "2": 2}, 7), ({"1": None, "2": 2}, 3), ({"2": True}, 1),
    ({" 4 ": 1, "4": 3, "0x10": 2, "16": 1}, 3), ({"-1": 1, "-2": 2, "Infinity": 1}, 4),
]


def test_distribucion_igual_a_node(legacy_js):
    # alumnos undefined: JSON.stringify omite la clave; aquí es None → null.
    js = legacy_js(f"""{json.dumps(HISTOGRAMAS)}.map(function (c) {{
      return m.pfDistribucion_(c[0], c[1]).map(function (f) {{
        return {{valor: f.valor, alumnos: f.alumnos === undefined ? null : f.alumnos,
                 acumulado: f.acumulado, porcentaje: f.porcentaje}};
      }});
    }})""")
    assert json_js([distribucion(h, t) for h, t in HISTOGRAMAS]) == json_js(js)


def test_distribucion_con_claves_int():
    assert distribucion({0: 7, 4: 1, 7: 1}, 9) == distribucion({"0": 7, "4": 1, "7": 1}, 9)
    with pytest.raises(ValueError):
        distribucion({5: 1, "5": 2}, 3)


def test_distribucion_con_nan_fijada():
    # Node 26.15.0: la clave "x" da NaN; V8 14.6 la deja donde cae en la inserción binaria.
    filas = distribucion({"05": 1, "5": 2, "x": 3, "-0": 4, "0": 5, "1e3": 6, "2.5": 7}, 10)
    assert [f["valor"] for f in filas[:5]] == [0, 0, 2.5, 5, 5]
    assert math.isnan(filas[5]["valor"]) and filas[5]["alumnos"] is None
    assert filas[6]["valor"] == 1000 and math.isnan(filas[6]["acumulado"])
    assert [f["porcentaje"] for f in filas[:5]] == [50, 100, 170, 190, 210]
