"""Paridad de ``motor/vigencia.py`` (huellas de la fotografía, PF_Io) y de ``objeto_js.stringify_js``.

Asertos de runTestsPF l. 5853-5858, 5895, 5912-5928 y 6146 con su valor escrito y, además,
comparación en vivo con Node: los hashes deben ser idénticos, no solo «distintos».
"""

from __future__ import annotations

import json

import pytest

from apoyo import FIXTURES, a_js, pf_fixture
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.objeto_js import igual_estricto, stringify_js
from motor.vigencia import (
    comparar_origen,
    hash_filas,
    hash_texto,
    huella_config_foto,
    huella_estado,
    huella_paralelos,
    revisar_fotografia,
)


def _cat(datos):
    return construir_catalogo(datos, config_por_defecto())


def _fx_dos():
    fx = pf_fixture()
    fx[6][3], fx[6][4], fx[6][5], fx[6][6], fx[6][7] = "ICI1111-1", "CATEDRA", "ANA", "S1", 30
    return fx


def _fx_movido():
    fx = pf_fixture()
    fx[3][0], fx[3][2] = "Mi 3 - 4", "3 - 4"
    return fx


def _fx_nuevo():
    fx = pf_fixture()
    fx[7][8], fx[7][9] = "ICI1111-2", "CATEDRA"
    return fx


def _fx_p01():
    """Rareza P-01: el bloque «constructor» da un id de texto y ``bloquesPorParalelo`` = ``[NaN]``."""
    fx = pf_fixture()
    fx[7][2], fx[7][3], fx[7][4] = "constructor", "ICI5555-1", "CATEDRA"
    return fx


# --- runTestsPF ---


def test_runtests_huellas():
    cfg, cat = config_por_defecto(), _cat(pf_fixture())
    o = {"pred": "p", "paralelos": "q", "config": "c"}
    sin_mejora = dict(cfg, usarBusquedaLocal=False)
    semilla = dict(cfg, semilla=1)
    assert huella_estado(cat, "marca", cfg) == huella_estado(cat, "marca", cfg)
    assert huella_estado(cat, "marca", cfg) != huella_estado(cat, "otra", cfg)
    assert huella_estado(cat, "marca", cfg) != huella_estado(_cat(_fx_dos()), "marca", cfg)
    assert len(huella_config_foto(cfg)) > 0 and "replicas" not in json.dumps(list(config_por_defecto()))
    assert hash_filas([["a", 1], ["b", 2]]) == hash_filas([["a", 1], ["b", 2]])
    assert hash_filas([["a", 1]]) != hash_filas([["a", 2]])
    assert hash_filas([["ab"]]) != hash_filas([["a", "b"]])
    assert huella_paralelos(_cat(_fx_movido())) == huella_paralelos(cat)
    assert huella_paralelos(_cat(_fx_nuevo())) != huella_paralelos(cat)
    assert comparar_origen(o, o) == ""
    assert comparar_origen(o, {"pred": "x", "paralelos": "q", "config": "c"}) == "cambió PREDICCION"
    assert comparar_origen(o, {"pred": "x", "paralelos": "y", "config": "c"}) == \
        "cambió PREDICCION; se agregaron o quitaron paralelos"
    assert huella_config_foto(cfg) != huella_config_foto(semilla)
    assert huella_config_foto(sin_mejora) != huella_config_foto(cfg)


# --- hashes en vivo ---

FILAS = [
    [],
    [[]],
    [["a", 1], ["b", 2]],
    [["ab"]],
    [["a", "b"]],
    [["id", "asignaturas"], [1, "ICI1111,ICI2222"], [2, ""], [3.5, True], [-0.0, False], [1e21, None]],
    [["ñandú 😀", "\u0001\n"], ["\ud800", "x\udfff"], [" ", "Ω" * 40]],
    [None, ["x"], 0, "", "texto", ["y"]],  # filas falsas → []; un texto se recorre por unidades
    [{"length": 2, "0": "a", "1": "b"}, {"0": "sin length"}, {"length": "1", "0": 7}, {"length": 2.5, "0": "a", "1": "b", "2": "c"}],
    [{"length": 2, "0": "hueco"}],  # fila[1] es undefined
    [["x"] * 300 for _ in range(50)],  # hashes largos: el | 0 y el >>> 0 importan
]


@pytest.mark.parametrize("i", range(len(FILAS)))
def test_hash_filas_como_node(legacy_js, i):
    assert hash_filas(FILAS[i]) == legacy_js(f"m.pfHashFilas_({json.dumps(FILAS[i])})")


def test_hash_filas_de_un_array_like(legacy_js):
    filas = {"length": 3, "0": ["a"], "1": None, "2": ["b", 2]}
    assert hash_filas(filas) == legacy_js(f"m.pfHashFilas_({json.dumps(filas)})")


TEXTOS = ["", "a", "abc", "ñandú 😀 \ud800 \udfff", "x" * 5000, "\u0000\u0001", '{"ICI1111-01":[0,7]}|m|4']


def test_hash_texto_como_node(legacy_js):
    assert [hash_texto(t) for t in TEXTOS] == legacy_js(f"{json.dumps(TEXTOS)}.map(function (t) {{ return m.pfHash_(t); }})")


GRILLAS = {"fixture": pf_fixture, "dos": _fx_dos, "movido": _fx_movido, "nuevo": _fx_nuevo, "p01": _fx_p01}


@pytest.mark.parametrize("nombre", sorted(GRILLAS))
def test_huellas_de_catalogo_como_node(legacy_js, nombre):
    datos = GRILLAS[nombre]()
    cfg = config_por_defecto()
    cfg["ventanaIdeal"] = 2.5
    py = [huella_paralelos(_cat(datos)), huella_estado(_cat(datos), " marca ", cfg),
          huella_estado(_cat(datos), None, config_por_defecto())]
    js = legacy_js(f"(function () {{ var cat = m.pfConstruirCatalogo_({a_js(datos)}, m.pfConfigPorDefecto()); "
                   "var c = m.pfConfigPorDefecto(); c.ventanaIdeal = 2.5; "
                   "return [m.pfHuellaParalelos_(cat), m.pfHuellaEstado_(cat, ' marca ', c), "
                   "m.pfHuellaEstado_(cat, null, m.pfConfigPorDefecto())]; })()")
    assert py == js


def test_huella_paralelos_escenario_b(legacy_js):
    h = json.loads((FIXTURES / "escenario-b" / "horario.json").read_text(encoding="utf-8"))
    cfg = config_por_defecto()
    assert huella_paralelos(construir_catalogo(h, cfg)) == legacy_js(
        "m.pfHuellaParalelos_(m.pfConstruirCatalogo_(JSON.parse(require('fs').readFileSync("
        "'fixtures/escenario-b/horario.json', 'utf8')), m.pfConfigPorDefecto()))")


def test_huella_paralelos_orden_utf16(legacy_js):
    """``sort()`` por unidades UTF-16, no por puntos de código ni por el orden de las claves."""
    cat = {"cursoParalelos": {"b": ["b-2", "b-10", "b-😀", "b-Ａ"], "10": ["10-01"], "a": [], "2": ["2-01"]}}
    js_cat = json.dumps(cat)
    assert huella_paralelos(cat) == legacy_js(f"m.pfHuellaParalelos_({js_cat})")


def test_huella_config_foto_como_node(legacy_js):
    cfg = config_por_defecto()
    variantes = [dict(cfg), dict(cfg, semilla=1), dict(cfg, usarBusquedaLocal=False), dict(cfg, ventanaIdeal=0.5),
                 dict(cfg, hojaMatriculas="OTRA ñ"), dict(cfg, semilla=None), dict(cfg, corregirSiglasConGuion="si")]
    sin_hoja = dict(cfg)
    del sin_hoja["hojaMatriculas"]  # undefined: se escribe «undefined», no «null»
    py = [huella_config_foto(c) for c in variantes + [sin_hoja]]
    js = legacy_js(f"(function () {{ var v = {a_js(variantes)}; var c = m.pfConfigPorDefecto(); delete c.hojaMatriculas; "
                   "v.push(c); v.unshift(m.pfConfigPorDefecto()); return v.map(function (x) { return m.pfHuellaConfigFoto_(x); }); })()")
    assert js[0] == py[0]  # config_por_defecto() es pfConfigPorDefecto()
    assert py == js[1:]


def test_comparar_origen_como_node(legacy_js):
    casos = [
        ({"pred": "p", "paralelos": "q", "config": "c"}, {"pred": "x", "paralelos": "y", "config": "z"}),
        ({"pred": "p"}, {"pred": "p", "paralelos": None}),  # undefined !== null
        ({}, {}),
        ({"pred": 1, "paralelos": True, "config": "1"}, {"pred": 1.0, "paralelos": 1, "config": 1}),
    ]
    assert [comparar_origen(g, a) for g, a in casos] == legacy_js(
        f"{a_js(casos)}.map(function (x) {{ return m.pfCompararOrigen_(x[0], x[1]); }})")


# --- revisar_fotografia: la decisión pura, con la lectura de Sheets sustituida en Node ---

_ORIGEN = {"pred": "P", "generada": "2026-12-11"}


@pytest.mark.parametrize("leida,huella_pred", [
    (None, "P"),
    ({"marca": "", "meta": None, "sello": "|"}, "P"),
    ({"marca": "Fotografía 1", "meta": None, "sello": "Fotografía 1|"}, "P"),
    ({"marca": "Fotografía 1", "meta": {"generada": "x"}, "sello": "s"}, "P"),
    ({"marca": "Fotografía 1", "meta": "texto", "sello": "s"}, "P"),
    ({"marca": "F", "sello": "F|g", "meta": "AL_DIA"}, "P"),
    ({"marca": "F", "sello": "F|g", "meta": "AL_DIA"}, "OTRA"),
    ({"marca": "F", "meta": "VIEJA"}, "P"),
])
def test_revisar_fotografia_como_node(legacy_js, leida, huella_pred):
    cfg, cat = config_por_defecto(), _cat(pf_fixture())
    if leida is not None and leida.get("meta") == "AL_DIA":
        leida = dict(leida, meta=dict(_ORIGEN, paralelos=huella_paralelos(cat), config=huella_config_foto(cfg)))
    elif leida is not None and leida.get("meta") == "VIEJA":
        leida = dict(leida, meta={"pred": "P", "paralelos": "viejos", "config": "c"})
    py = revisar_fotografia(leida, huella_pred, cat, cfg)
    js = legacy_js(
        f"(function () {{ m.pfLeerMetaFotografia_ = function () {{ return {a_js(leida)}; }}; "
        f"m.pfHuellaPrediccion_ = function () {{ return {a_js(huella_pred)}; }}; "
        "return m.pfRevisarFotografia_(m.pfConfigPorDefecto(), m.pfConstruirCatalogo_(m.pfFixture_(), "
        "m.pfConfigPorDefecto()), false); })()")
    assert stringify_js(py) == json.dumps(js, ensure_ascii=False, separators=(",", ":"))


def test_revisar_fotografia_al_dia():
    cfg, cat = config_por_defecto(), _cat(pf_fixture())
    meta = {"pred": "P", "paralelos": huella_paralelos(cat), "config": huella_config_foto(cfg)}
    r = revisar_fotografia({"marca": "F", "meta": meta, "sello": "F|"}, "P", cat, cfg)
    assert r["alDia"] is True and r["motivo"] == ""
    r = revisar_fotografia({"marca": "F", "meta": meta, "sello": "F|"}, "P", _cat(_fx_nuevo()), cfg)
    assert r == {"alDia": False, "motivo": "se agregaron o quitaron paralelos", "marca": "F", "sello": "F|", "meta": meta}


# --- objeto_js: JSON.stringify y === ---

VALORES = [
    None, True, False, 0, -0.0, 1, 2.5, 1e21, 1e-7, 123456789012345680000, float("nan"), float("inf"),
    "", 'a"b\\c', "\b\f\n\r\t\u0000\u001f\u007f ", "ñ😀\ud800x\udfff", "😀",
    [1, "a", None, [2, {}]],
    {"b": 1, "10": [0, 7], "2": "x", "a": {"1": None, "z": float("nan")}, "4294967295": 0, "-1": 1, "01": 2},
    {3: [1], "constructor": 2},
]


def test_stringify_js_como_node(legacy_js):
    literal = json.dumps(VALORES, allow_nan=True).replace("NaN", "NaN").replace("Infinity", "Infinity")
    assert [stringify_js(v) for v in VALORES] == legacy_js(f"{literal}.map(function (v) {{ return JSON.stringify(v); }})")


def test_stringify_js_tipos_no_admitidos():
    with pytest.raises(TypeError):
        stringify_js({1, 2})


def test_igual_estricto():
    assert igual_estricto(1, 1.0) and igual_estricto("a", "a") and igual_estricto(None, None)
    assert not igual_estricto(True, 1) and not igual_estricto(1, "1") and not igual_estricto(float("nan"), float("nan"))
    assert igual_estricto(True, True) and not igual_estricto(0, False)
