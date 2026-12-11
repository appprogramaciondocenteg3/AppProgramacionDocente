"""Codificación PF1 y estimación por fila → motor.fotografia. HANDOFF §4.2 y R-GUA-04.

pfCodificarFotografia_ (l. 3522), pfDecodificarFotografia_ (l. 3544) y
pfEstimacionesPorFila_ (l. 3182). Comparación con Node: JSON con orden.
"""

from __future__ import annotations

import math

import pytest
from apoyo import a_js, json_js

from motor.fotografia import codificar_fotografia, decodificar_fotografia, estimaciones_por_fila

NAN = math.nan
INF = math.inf


# --- asertos de runTestsPF ---


def test_runtests_comprimir_y_descomprimir():
    fz = [["ICI1111-01", "ICI2222-02"], [], ["FIN100-14-06"], ["MAT1002-XX", "ICI1111-01", "ICI2222-02"]]
    assert decodificar_fotografia(codificar_fotografia(fz)) == fz  # l. 6049
    grande = [[f"P{g}-01", f"P{(g * 7) % 1500}-02"] for g in range(1500)]
    texto = codificar_fotografia(grande)
    assert texto.startswith("PF1;3;1500;")  # más de 1 296 paralelos: 3 caracteres
    assert json_js(decodificar_fotografia(texto)) == json_js(grande)  # l. 6050-6052
    assert decodificar_fotografia("PF1;2;3;A,B\n00,01") is None  # l. 6053


def test_runtests_estimacion_por_fila():
    estz = estimaciones_por_fila(["ICD1341-1", "MAT1002-XX", "", "ICI9999-2"],
                                 {"ICD1341-01": 580, "MAT1002-XX": 1040, "ICI5444-01": 20}, 20)
    assert json_js(estz["valores"]) == json_js([[29], [52], [""], [""]])  # l. 6085
    assert [estz["conDato"], estz["fuera"]] == [2, ["ICI5444-01"]]  # l. 6086


# --- ida y vuelta en vivo ---

_FOTOS = [
    [],
    [[]],
    [[], []],
    [["A-01"]],
    [["a;b", "c"], ["c"]],  # «;» sobrevive; «,» parte el paralelo
    [["x,y"], ["z"]],
    [["constructor", "A-01"], ["__proto__"], ["toString"]],
    [[5, 5.0, "5", None, True, 1.5], ["5"]],
    [["ñandú-01", "😀-02"], ["😀-02"]],
    "AB",
    [["A-01"], "CD"],
    [[f"P{i}-01" for i in range(1296)]],
    [[f"P{i}-01" for i in range(1297)]],
]


@pytest.mark.parametrize("i", range(len(_FOTOS)))
def test_codificar_y_decodificar_igual_a_node(legacy_js, i):
    foto = _FOTOS[i]
    js = legacy_js(f"""(function () {{ var t = m.pfCodificarFotografia_({a_js(foto)});
      return [t, m.pfDecodificarFotografia_(t)]; }})()""")
    texto = codificar_fotografia(foto)
    assert texto == js[0]
    assert json_js(decodificar_fotografia(texto)) == json_js(js[1])


def test_mas_de_46656_paralelos_igual_a_node(legacy_js):
    """El código 46 656 sale con 4 caracteres y la decodificación da otra fotografía."""
    foto = [[f"P{i}"] for i in range(46660)]
    js = legacy_js("""(function () { var g = []; for (var i = 0; i < 46660; i++) g.push(["P" + i]);
      var t = m.pfCodificarFotografia_(g), d = m.pfDecodificarFotografia_(t);
      return [t.length, t.split("\\n")[1].split(",").slice(46654, 46658), d && d.slice(46654, 46658)]; })()""")
    texto = codificar_fotografia(foto)
    assert len(texto) == js[0]
    assert texto.split("\n")[1].split(",")[46654:46658] == js[1] == ["zzy", "zzz", "1000", "1001"]
    otra = decodificar_fotografia(texto)
    assert otra[46654:46658] == js[2] == [["P46654"], ["P46655"], ["P1296", "P0"], ["P1296", "P1"]]


def test_fila_none_lanza_como_js(legacy_js):
    js = legacy_js("(function () { try { return m.pfCodificarFotografia_([null]); } "
                   "catch (e) { return e.constructor.name; } })()")
    assert js == "TypeError"
    with pytest.raises(TypeError):
        codificar_fotografia([None])


# --- textos PF1 malformados ---

_TEXTOS = [
    "", "PF1", "PF1;", "PF2;2;1;a\n00", "pf1;2;1;a\n00", " PF1;2;1;a\n00",
    "PF1;2;1;a", "PF1;2;1;a\n", "PF1;2;1;a\n00", "PF1;2;0;\n", "PF1;2;1;\n", "PF1;2;1;\n00",
    "PF1;2;2;a\n00", "PF1;2;2;a,b\n00,01", "PF1;2;2;a,b\n0001,", "PF1;2;1;a,b\n000",
    "PF1;2;1;a\n0", "PF1;2;1;a\n-0", "PF1;2;1;a\n+0", "PF1;2;1;a\n 0", "PF1;2;1;a,b\n\t1",
    "PF1;2;1;a\n-1", "PF1;2;1;a,b\n-1", "PF1;2;1;a,b\n+1", "PF1;2;1;a,b\n0z", "PF1;2;1;a,b\n1g", "PF1;2;1;a\n$0", "PF1;2;1;a\nZZ",
    "PF1;x;1;a\n00", "PF1;;1;a\n00", "PF1;0;1;a\n00", "PF1;-2;1;a\n00", "PF1;1.5;1;a,b\n0101",
    "PF1;Infinity;1;a\n0", "PF1;0x2;1;a\n00", "PF1;2; 1 ;a\n00", "PF1;2;1.0;a\n00", "PF1;2;x;a\n00",
    "PF1;2\n00", "PF1;2;1;a;b,c\n0001", "PF1;3;1;a,b\n000001", "PF1;1;1;a,b\n01",
    "PF1;2;1;a,b\n😀0", "PF1;2;1;😀,b\n0001", "PF1;2;1;a\r\n00", "PF1;2;1;a\n00\n00",
    "PF1;2;1;a\n０0", "PF1;2;1;a,b\n0 1",
]


def test_textos_malformados_igual_a_node(legacy_js):
    js = legacy_js(f"{a_js(_TEXTOS)}.map(function (t) {{ return m.pfDecodificarFotografia_(t); }})")
    for t, r in zip(_TEXTOS, js, strict=True):
        assert json_js(decodificar_fotografia(t)) == json_js(r), repr(t)


@pytest.mark.parametrize("valor,js", [(None, "null"), (0, "0"), (False, "false"), (NAN, "NaN"),
                                      (["PF1;2;1;a\n00"], '["PF1;2;1;a\\n00"]'), (5, "5"),
                                      (True, "true"), ({"a": 1}, '{"a": 1}')])
def test_texto_que_no_es_texto_igual_a_node(legacy_js, valor, js):
    r = legacy_js(f"(function () {{ try {{ return m.pfDecodificarFotografia_({js}); }} "
                  "catch (e) { return e.constructor.name; } })()")
    try:
        py = decodificar_fotografia(valor)
    except TypeError:
        py = "TypeError"
    assert py == r


# --- estimación por fila en vivo ---

_ESTIMACIONES = [
    (["ICD1341-1", "MAT1002-XX", "", "ICI9999-2"], {"ICD1341-01": 580, "MAT1002-XX": 1040, "ICI5444-01": 20}, 20),
    (["X1234-1", "b"], {"X1234-01": 30, "constructor": 5, "Zeta-01": 1, "alfa-01": 2, "Ábaco-01": 3,
                        "10": 4, "😀-01": 1, "Ａ-01": 1, "2": 0}, 20),
    (["AAA1001-1", "AAA1001-01", None, 7, "AAA1001-2"], {"AAA1001-01": 10, "AAA1001-02": 30}, 20),
    (["AAA1001-1"], {"AAA1001-01": 10}, 0),
    (["AAA1001-1"], {"AAA1001-01": 10}, None),
    (["AAA1001-1"], {"AAA1001-01": 10}, "20"),
    (["AAA1001-1"], {"AAA1001-01": 10}, "0"),
    (["AAA1001-1"], {"AAA1001-01": 0}, "0"),
    (["AAA1001-1"], {"AAA1001-01": 10}, NAN),
    (["AAA1001-1"], {"AAA1001-01": 10}, "abc"),
    (["AAA1001-1"], {"AAA1001-01": 30}, 20),
    (["AAA1001-1"], {"AAA1001-01": -30}, 20),
    (["AAA1001-1", "AAA1001-2"], {"AAA1001-01": "45", "AAA1001-02": None, "Q-01": "7", "R-01": NAN,
                                  "S-01": True, "T-01": -1}, 20),
    (["constructor-1", "toString"], {"constructor-01": 3, "toString": 2}, 1),
    # Revisión, H6: «constructor-» se normaliza a «constructor», una clave del prototipo.
    (["constructor-", "toString-", "valueOf-", "__proto__-"], {"A-01": 1}, 1),
    (["constructor-", "toString-"], {"constructor": 4, "A-01": 1}, 1),
    ([], {}, 1),
]


@pytest.mark.parametrize("i", range(len(_ESTIMACIONES)))
def test_estimaciones_igual_a_node(legacy_js, i):
    hoja, ocupacion, r = _ESTIMACIONES[i]
    js = legacy_js(f"m.pfEstimacionesPorFila_({a_js(hoja)}, {a_js(ocupacion)}, {a_js(r)})")
    assert json_js(estimaciones_por_fila(hoja, ocupacion, r)) == json_js(js)


def test_estimacion_redondea_como_math_round():
    """½ hacia +∞ (``Math.round``), no al par: 30/20 = 1,5 → 2 y −30/20 = −1,5 → −1."""
    assert estimaciones_por_fila(["A1234-1"], {"A1234-01": 30}, 20)["valores"] == [[2]]
    assert estimaciones_por_fila(["A1234-1"], {"A1234-01": 50}, 20)["valores"] == [[3]]
    assert estimaciones_por_fila(["A1234-1"], {"A1234-01": -30}, 20)["valores"] == [[-1]]


@pytest.mark.parametrize("hoja", [["ICD1341-1"], ["", None, "ICD1341-1"], ["", None, "abc"]])
def test_revision_h5_ocupacion_con_clave_propia_hasownproperty(legacy_js, hoja):
    """H5: ``ocupacion.hasOwnProperty`` es un número: JS lanza TypeError en la primera fila con id."""
    ocupacion = {"hasOwnProperty": 3, "ICD1341-01": 5}
    js = legacy_js(f"""(function () {{ try {{ return m.pfEstimacionesPorFila_({a_js(hoja)}, {a_js(ocupacion)}, 1); }}
      catch (e) {{ return e.constructor.name; }} }})()""")
    try:
        py = json_js(estimaciones_por_fila(hoja, ocupacion, 1))
    except TypeError:
        py = json_js("TypeError")
    assert py == json_js(js)
