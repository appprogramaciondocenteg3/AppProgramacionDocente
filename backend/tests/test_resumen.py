"""Paridad del resumen (G-06, G-07) → motor.resumen. HANDOFF §4.3 R-MET-05.

pfArmarResumen_ (l. 2669), pfChoquesPrincipales_ (l. 2617) y pfEtiquetaBloque_ (l. 608).
G-06 y G-07 son de punta a punta: catálogo, cursos, fotografía, estado, ocupación y
resumen salen de Python, con las llamadas de ``tools/paridad/generar-esperados.js``.
Los textos están en ``test_resumen_texto.py``.
"""

from __future__ import annotations

import json
import math

import pytest
from apoyo import FIXTURES, a_js, json_js, pf_fixture

from motor.catalogo import construir_catalogo, ocupacion_completa
from motor.config import config_por_defecto
from motor.constantes import etiqueta_bloque
from motor.fotografia import construir_fotografia, cursos_por_alumno
from motor.metricas import estado_desde_fotografia
from motor.objeto_js import cortar_lista_js, ordenar_numeros, ordenar_v8
from motor.resumen import armar_resumen, bloques_texto, choques_principales

NAN = math.nan
ESCENARIO_B = FIXTURES / "escenario-b"


def _leer(nombre):
    return json.loads((ESCENARIO_B / nombre).read_text(encoding="utf-8"))


# --- G-06 / G-07 ---


@pytest.mark.parametrize("busqueda_local,g", [(True, "G-06"), (False, "G-07")])
def test_g06_g07_estado_y_resumen(esperado, busqueda_local, g):
    param = _leer("config.json")
    cfg = config_por_defecto()
    cfg["semilla"] = param["semilla"]
    cfg["ventanaIdeal"] = param["ventanaIdeal"]
    cfg["usarBusquedaLocal"] = busqueda_local
    cat = construir_catalogo(_leer("horario.json"), cfg)
    foto = construir_fotografia(cursos_por_alumno(_leer("prediccion.json"), cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    res = armar_resumen(cat, ocupacion_completa(cat, foto), est, param["replicas"], busqueda_local, 8, foto)
    g_res = esperado(g)["resultado"]
    assert json_js({k: est[k] for k in g_res["estado"]}) == json_js(g_res["estado"])
    assert json_js(res) == json.dumps(g_res["resumen"], ensure_ascii=False)  # claves, orden y valores
    for clave in ("alumnos", "alumnosConChoque", "porcentajeConChoque", "choques", "ventanasPorAlumno", "desbalance"):
        assert res[clave] == g_res["resumen"][clave], clave  # exactos, sin tolerancia
    assert res["porcentajeConChoque"] == 11.11111111111111
    assert res["ventanasPorAlumno"] == (1.2222222222222223 if busqueda_local else 1.3333333333333333)
    assert "fo" not in json_js(res).lower().replace("foto", "")  # V-12: el resumen no trae la FO


# --- asertos de runTestsPF (l. 6154-6186 y 6258) ---

_OC_R = {"ICI1111-01": 40, "ICI2222-01": 30, "ICI2222-02": 10, "ICI3333-01": 20, "ICI4444-01": 20}
_EST_R = {"conCarga": 40, "totChoques": 6, "totVentanaCruda": 100, "histChoques": {"0": 36, "1": 2, "2": 2}}


def _catalogo_pf():
    return construir_catalogo(pf_fixture(), config_por_defecto())


def test_runtests_resumen_cifras():
    res = armar_resumen(_catalogo_pf(), _OC_R, _EST_R, 2, False, 8)
    assert [res["alumnos"], res["alumnosConChoque"], res["porcentajeConChoque"], res["choques"],
            res["ventanasPorAlumno"], res["desbalance"]] == [20, 2, 10, 3, 2.5, 5]
    assert [[p["curso"], p["desviacion"]] for p in res["peores"]] == [["ICI2222", 5]]
    assert res["choquesTop"] == []


def test_runtests_choques_principales():
    bp = {"A-01": [3], "B-01": [3], "C-01": [3, 9], "D-01": [9], "E-01": [20]}
    foto = [["A-01", "B-01"], ["A-01", "B-01", "C-01"], ["C-01", "D-01"], ["C-01", "D-01"], ["C-01", "D-01"], ["E-01"]]
    assert [[p["a"], p["b"], bloques_texto(p), p["alumnos"]] for p in choques_principales(foto, bp, 10)] == [
        ["C-01", "D-01", etiqueta_bloque(9), 3], ["A-01", "B-01", etiqueta_bloque(3), 2],
        ["A-01", "C-01", etiqueta_bloque(3), 1], ["B-01", "C-01", etiqueta_bloque(3), 1]]
    grupo = choques_principales([["P-01", "Q-XX"], ["P-01", "Q-XX"], ["Q-XX", "R-XX"]],
                                {"P-01": [3, 10], "Q-XX": [3, 10], "R-XX": [3]}, 10)
    assert [[p["a"], p["b"], len(p["bloques"]), p["alumnos"]] for p in grupo] == [["P-01", "Q-XX", 2, 2]]


def test_runtests_resumen_con_fotografia():
    sin_traslape = armar_resumen(_catalogo_pf(), _OC_R, _EST_R, 2, False, 8,
                                 [["ICI1111-01", "ICI2222-01"], ["ICI1111-01", "ICI2222-01"]])
    assert sin_traslape["choquesTop"] == []
    cat = {"bloquesPorParalelo": {"X-01": [0], "Y-01": [0]}, "asignaturas": [], "cursoParalelos": {}}
    res = armar_resumen(cat, {}, _EST_R, 2, False, 8, [["X-01", "Y-01"]] * 3)
    assert [[p["a"], p["b"], p["alumnos"]] for p in res["choquesTop"]] == [["X-01", "Y-01", 1.5]]


def test_runtests_resumen_de_contexto_igual_a_node(legacy_js):
    """l. 6258: el resumen de pfResumenDeContexto_ (caché) es el calculado; aquí, el de Python."""
    cfg = config_por_defecto()
    cat = _catalogo_pf()
    matricula = [["rut", "asignaturas"], [1, "ICI1111, ICI2222"], [2, "ICI1111, ICI3333"],
                 [3, "ICI2222, ICI4444"], [4, "ICI1111, ICI2222, ICI3333, ICI4444"]]  # pfMatriculaFixture_
    foto = construir_fotografia(cursos_por_alumno(matricula, cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    res = armar_resumen(cat, ocupacion_completa(cat, foto), est, 1, True, 8, foto)
    js = legacy_js("""(function () {
      var cfg = m.pfConfigPorDefecto(), cat = m.pfConstruirCatalogo_(m.pfFixture_(), cfg);
      var foto = m.pfConstruirFotografia_(m.pfCursosPorAlumno_(m.pfMatriculaFixture_(), cat, cfg), cat, cfg);
      var est = m.pfEstadoDesdeFotografia_(foto.fotografia, cat.bloquesPorParalelo, cfg.ventanaIdeal);
      var ctx = m.pfContexto_(cat, foto.fotografia, cfg, m.pfRecursos_(m.pfFixture_(), cat));
      ctx.estado = est; ctx.replicas = 1; ctx.busquedaLocal = true;
      var cifras = m.pfArmarResumen_(cat, m.pfOcupacionCompleta_(cat, foto.fotografia), est, 1, true, 8, foto.fotografia);
      return [m.pfResumenDeContexto_(ctx), JSON.stringify(cifras) === JSON.stringify(m.pfResumenDeContexto_(ctx))];
    })()""")
    assert js[1] is True
    assert json_js(res) == json_js(js[0])


# --- en vivo con Node ---

_CAT = {
    "asignaturas": ["U", "D", "C", "T", "Z", "E"],
    "cursoParalelos": {
        "U": ["U-01"], "D": ["D-02", "D-01"], "C": ["C-05", "C-01", "C-03", "C-02", "C-04"],
        "T": ["T-01", "T-XX"], "Z": [], "E": ["E-😀", "E-Ａ", "E-1"],
    },
    "bloquesPorParalelo": {
        "U-01": [0], "D-01": [1, 2], "D-02": [1], "C-01": [3], "C-02": [3, 10], "C-03": [10], "C-04": [34],
        "C-05": [3], "T-01": [3], "T-XX": [10], "E-😀": [0], "E-Ａ": [0], "E-1": [5],
    },
}
_OCUPACIONES = [
    {},
    {"U-01": 4, "D-01": 3, "D-02": 3, "C-01": 5, "C-02": 0, "C-03": 9, "C-04": 1, "C-05": 2, "T-01": 7, "T-XX": 1},
    {"D-01": 6, "D-02": 2, "C-01": 4, "C-02": 4, "C-03": 4, "C-04": 4, "C-05": 4, "T-01": 2, "T-XX": 6,
     "E-😀": 1, "E-Ａ": 2, "E-1": 3},
    {"D-01": 10, "C-03": 7, "T-01": 1.5, "E-1": 2},
]
_ESTADOS = [
    {"conCarga": 9, "totChoques": 1, "totVentanaCruda": 11, "histChoques": {"0": 8, "1": 1}},
    {"conCarga": 0, "totChoques": 0, "totVentanaCruda": 0, "histChoques": {}},
    {"conCarga": 7, "totChoques": 3, "totVentanaCruda": 5, "histChoques": {"1": 3}},
]
_FOTOS = [
    None, [], [["U-01"], ["D-01", "C-01"]],
    [["D-01", "D-02"], ["C-01", "C-02", "C-05", "T-01"], ["C-02", "C-03", "T-XX"], ["E-😀", "E-Ａ", "U-01"],
     ["C-01", "C-05"], None, ["C-01", "C-01", "T-01"], ["E-1"]],
]


@pytest.mark.parametrize("replicas", [1, 3, 20, 0, None, "", "2", "x"])
def test_resumen_igual_a_node(legacy_js, replicas):
    casos = [(o, e, f, lim) for o in range(len(_OCUPACIONES)) for e in range(len(_ESTADOS))
             for f in range(len(_FOTOS)) for lim in (8, 2)]
    js = legacy_js(f"""(function () {{
      var cat = {a_js(_CAT)}, oc = {a_js(_OCUPACIONES)}, es = {a_js(_ESTADOS)}, fo = {a_js(_FOTOS)};
      return {a_js(casos)}.map(function (c) {{
        return m.pfArmarResumen_(cat, oc[c[0]], es[c[1]], {a_js(replicas)}, c[2] % 2 === 0, c[3], fo[c[2]]);
      }});
    }})()""")
    for (o, e, f, lim), esperado_js in zip(casos, js):
        res = armar_resumen(_CAT, _OCUPACIONES[o], _ESTADOS[e], replicas, f % 2 == 0, lim, _FOTOS[f])
        assert json_js(res) == json_js(esperado_js), (o, e, f, lim)


def test_resumen_empates_y_ocupacion_nan_igual_a_node(legacy_js):
    """Empates de desviación (por nombre); ocupación NaN en todas (orden total por nombre)."""
    cat = {"asignaturas": ["B", "A", "C"], "cursoParalelos": {"A": ["A-1", "A-2"], "B": ["B-1", "B-2"], "C": ["C-1", "C-2"]},
           "bloquesPorParalelo": {}}
    for oc in ({"A-1": 1, "A-2": 3, "B-1": 3, "B-2": 1, "C-1": 2, "C-2": 2},
               {"A-1": NAN, "B-1": NAN, "C-2": NAN}):
        js = legacy_js(f"m.pfArmarResumen_({a_js(cat)}, {_js_nan(oc)}, {a_js(_ESTADOS[0])}, 1, true)")
        assert json_js(armar_resumen(cat, oc, _ESTADOS[0], 1, True, None)) == json_js(js)


def _js_nan(d):
    return "{" + ", ".join(f"{json.dumps(k)}: {'NaN' if isinstance(v, float) and math.isnan(v) else json.dumps(v)}"
                           for k, v in d.items()) + "}"


def test_resumen_nan_mezclado_valor_escrito():
    """Una σ NaN junto a otras numéricas (ocupación ±∞): el orden depende de V8 (H8).

    Una ocupación NaN no basta: ``NaN || 0`` también vale 0 en el desbalance. Valor de
    V8 14.6 (el algoritmo de ``ordenar_numeros``) escrito; Node 22 (V8 12.4) da
    ``C A B D E`` porque arma una corrida también con menos de 8 elementos.
    """
    cat = {"asignaturas": ["B", "A", "C", "D", "E"],
           "cursoParalelos": {k: [k + "-1", k + "-2"] for k in "ABCDE"}, "bloquesPorParalelo": {}}
    oc = {"A-1": 1, "A-2": 3, "B-1": math.inf, "C-1": 4, "D-1": 2, "E-1": -math.inf}
    res = armar_resumen(cat, oc, _ESTADOS[0], 1, True, 8)
    assert [p["curso"] for p in res["peores"]] == ["A", "B", "C", "D", "E"]
    assert math.isnan(res["peores"][1]["desviacion"])


def test_resumen_ocupacion_nan_vale_cero_igual_a_node(legacy_js):
    cat = {"asignaturas": ["B", "A", "C", "D"],
           "cursoParalelos": {k: [k + "-1", k + "-2"] for k in "ABCD"}, "bloquesPorParalelo": {}}
    oc = {"A-1": 1, "A-2": 3, "B-1": NAN, "C-1": 4, "D-1": 2}
    js = legacy_js(f"m.pfArmarResumen_({a_js(cat)}, {_js_nan(oc)}, {a_js(_ESTADOS[0])}, 1, true, 8)")
    res = armar_resumen(cat, oc, _ESTADOS[0], 1, True, 8)
    assert json_js(res) == json_js(js)
    assert [p["curso"] for p in res["peores"]] == ["C", "A", "D", "B"]  # B: NaN → 0 alumnos, σ 0


def test_resumen_numero_del_paralelo_igual_a_node(legacy_js):
    ps = ["AAA1001-01", "MAT1000-XX", "FIN100-14-06", "IER010-100", "A", "😀1", "A-😀", "X-00", "0"]
    cat = {"asignaturas": ["Q"], "cursoParalelos": {"Q": ps}, "bloquesPorParalelo": {}}
    js = legacy_js(f"m.pfArmarResumen_({a_js(cat)}, {{}}, {a_js(_ESTADOS[0])}, 1, false, 8)")
    res = armar_resumen(cat, {}, _ESTADOS[0], 1, False, 8)
    assert json_js(res) == json_js(js)
    numeros = {p["paralelo"]: p["numero"] for p in res["peores"][0]["paralelos"]}
    assert [numeros[p] for p in ps[:5]] == ["1", "XX", "6", "0", "A"]
    assert numeros["😀1"] == "\ude001"  # sustituto suelto, como JS


_BP = {
    "A-01": [3, 10, float("nan")], "B-01": [3, 10, 1.5, -1], "C-XX": [3, 35], "D-XX": [3, 35], "P|1": [3], "Q": [3],
    "😀": [0], "Ａ": [0], "Z": "34", "N": 5, "V-01": [], "W-01": [20, 20],
}
_FOTOS_CH = [
    [],
    [["A-01", "B-01"], ["A-01", "B-01"], ["C-XX", "D-XX"], ["C-XX", "D-XX", "A-01"], None, ["A-01"]],
    [["P|1", "Q"], ["😀", "Ａ", "Z", "N"], ["W-01", "V-01"], ["W-01", "W-01"], "AB", ["Z", "C-XX"]],
    [[f"P{i:02d}", f"P{j:02d}"] for i in range(7) for j in range(i + 1, 7) for _ in range(1 + (i * j) % 3)],
]


@pytest.mark.parametrize("limite", [10, None, 0, 3, -2, 2.7, "4", float("inf")])
def test_choques_principales_igual_a_node(legacy_js, limite):
    bp = dict(_BP)
    bp.update({f"P{i:02d}": [i % 3, 7] for i in range(7)})
    js = legacy_js(f"""(function () {{
      var bp = {_js_nan_lista(bp)};
      return {a_js(_FOTOS_CH)}.map(function (f) {{ return m.pfChoquesPrincipales_(f, bp, {_lim_js(limite)}); }});
    }})()""")
    for foto, esperado_js in zip(_FOTOS_CH, js):
        assert json_js(choques_principales(foto, bp, limite)) == json_js(esperado_js)
    if limite in (10, None, 0):
        assert len(js[3]) == 10  # más de 10 pares: se cortan en 10


def _lim_js(x):
    if x is None:
        return "undefined"
    if isinstance(x, float) and math.isinf(x):
        return "Infinity"
    return json.dumps(x)


def _js_nan_lista(bp):
    partes = []
    for k, v in bp.items():
        if isinstance(v, list):
            v_js = "[" + ", ".join("NaN" if isinstance(b, float) and math.isnan(b) else json.dumps(b) for b in v) + "]"
        else:
            v_js = json.dumps(v)
        partes.append(f"{json.dumps(k, ensure_ascii=False)}: {v_js}")
    return "{" + ", ".join(partes) + "}"


def test_choques_principales_rarezas():
    """«|» parte la clave (SPEC); un bloque NaN va al final del for…in; un par repetido no cuenta."""
    res = choques_principales([["P|1", "Q"]], {"P|1": [3], "Q": [3]}, 10)
    assert [(p["a"], p["b"], p["bloques"][0]["bloque"]) for p in res] == [("P", "1", "undefined undefined")]
    assert math.isnan(res[0]["bloques"][0]["idBloque"])
    assert choques_principales([["A-01", "A-01"]], {"A-01": [3]}, 10) == []
    with pytest.raises(TypeError):
        choques_principales([["A-01", "B-01"]], {"A-01": ["constructor"], "B-01": ["constructor"]}, 10)


def test_choques_varios_bloques_nan_igual_a_node(legacy_js):
    """Bloques de texto (NaN) en un par: el for…in deja los enteros ascendentes y los NaN al
    final, la forma que todas las versiones de V8 dejan tal cual (H8, opción c)."""
    bp = {"A-01": [5, "x", 3, "y", 1], "B-01": [5, "x", 3, "y", 1]}
    js = legacy_js(f"m.pfChoquesPrincipales_([[\"A-01\", \"B-01\"]], {a_js(bp)}, 10)")
    assert json_js(choques_principales([["A-01", "B-01"]], bp, 10)) == json_js(js)


def test_choques_mas_de_10_pares():
    foto = [[f"P{i:02d}", f"P{j:02d}"] for i in range(6) for j in range(i + 1, 6)]
    res = choques_principales(foto, {f"P{i:02d}": [1] for i in range(6)}, None)
    assert len(res) == 10 and [p["a"] + p["b"] for p in res][:2] == ["P00P01", "P00P02"]


# --- etiqueta_bloque y ayudantes ---


def test_etiqueta_bloque_igual_a_node(legacy_js):
    ids = list(range(-2, 37)) + [1.5, -0.5, 34.5, 1e21, "3", " 4 ", "x", None, True]
    js = legacy_js(f"{a_js(ids)}.concat([NaN, Infinity, -Infinity, -0]).map(m.pfEtiquetaBloque_)")
    assert [etiqueta_bloque(i) for i in ids + [NAN, math.inf, -math.inf, -0.0]] == js
    assert etiqueta_bloque(1) == "Lu 3 - 4" and etiqueta_bloque(NAN) == "undefined undefined"


def test_cortar_lista_igual_a_node(legacy_js):
    fines = [0, 3, 10, -1, -20, 2.9, -1.5, "2", "", "x", None, True]
    js = legacy_js(f"{a_js(fines)}.concat([Infinity, -Infinity, NaN]).map(function (f) {{ return [1, 2, 3, 4].slice(0, f); }})")
    assert [cortar_lista_js([1, 2, 3, 4], f) for f in fines + [math.inf, -math.inf, NAN]] == js


def test_ordenar_v8_con_resta_es_ordenar_numeros():
    for valores in ([3, NAN, 1, 2], [NAN, 5, 4, 3, 2, 1, NAN, 0, 9], list(range(20, 0, -1)) + [NAN, 7]):
        a = ordenar_numeros(valores)
        b = ordenar_v8(valores, lambda x, y: x - y)
        assert [repr(x) for x in a] == [repr(x) for x in b]


def test_ordenar_v8_64_o_mas_sin_orden_total_lanza():
    with pytest.raises(NotImplementedError):
        ordenar_v8(list(range(64)), lambda x, y: x - y, total=False)
    assert ordenar_v8(list(range(70, 0, -1)), lambda x, y: x - y) == list(range(1, 71))


@pytest.mark.parametrize("limite", [None, 0, 3, "9", -1])
def test_resumen_limite_de_peores_igual_a_node(legacy_js, limite):
    """Más de 8 asignaturas con 2+ paralelos: ``limite || 8`` corta en 8; empates de σ por nombre."""
    asignaturas = [f"S{i}" for i in (9, 3, 7, 1, 5, 2, 8, 4, 6, 0)]
    cat = {"asignaturas": asignaturas, "cursoParalelos": {a: [a + "-1", a + "-2"] for a in asignaturas},
           "bloquesPorParalelo": {}}
    oc = {a + "-1": int(a[1]) % 4 for a in asignaturas}
    js = legacy_js(f"m.pfArmarResumen_({a_js(cat)}, {a_js(oc)}, {a_js(_ESTADOS[0])}, 1, false, {_lim_js(limite)})")
    res = armar_resumen(cat, oc, _ESTADOS[0], 1, False, limite)
    assert json_js(res) == json_js(js)
    if limite in (None, 0):
        assert len(res["peores"]) == 8
