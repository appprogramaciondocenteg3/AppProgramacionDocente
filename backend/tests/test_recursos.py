"""Paridad de ``motor/recursos.py`` con PF_Recursos (PF_Todo.gs l. 872-1095).

Cada aserto de runTestsPF sobre estas funciones (l. 5743-5756, 5809-5822, 6206-6242 y
6423-6456) va con su valor escrito **y** con la comparación en vivo con Node. Además,
casos borde y el escenario B completo que usará la Sesión 10 (G-09 y G-10).
"""

from __future__ import annotations

import copy
import json

import pytest

from apoyo import FIXTURES, a_js, json_js, pf_fixture
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.recursos import (
    ACTIVIDADES_CON_PROFESOR,
    buscar_columna,
    conflictos,
    construir_recursos,
    lista_profesores,
    nombre_comparable,
    otros_en,
    paralelos_con_taller,
    profesor_del_paralelo,
    profesores_de_clase,
    puede_en_bloque,
    separar_iniciales,
    sigla_de_profesor,
)


def _rec(datos, horas=None):
    return construir_recursos(datos, construir_catalogo(datos, config_por_defecto()), horas)


def _js_rec(datos, horas=None) -> str:
    """Expresión JS: los recursos de ``datos`` con el catálogo por defecto (variable ``r``)."""
    h = "undefined" if horas is None else a_js(horas)
    return (f"var d = {a_js(datos)}; var cat = m.pfConstruirCatalogo_(d, m.pfConfigPorDefecto()); "
            f"var r = m.pfRecursos_(d, cat, {h});")


def _vivo(legacy_js, preparar: str, expresion: str):
    return legacy_js(f"(function () {{ {preparar} return {expresion}; }})()")


def _igual_js(py, js) -> None:
    """Mismo JSON que ``JSON.stringify`` de Node, con el orden de las claves."""
    assert json_js(py) == json.dumps(js, ensure_ascii=False)


def _fx_sin():
    fx = pf_fixture()
    fx[2][5] = ""  # ICI1111-1 sin profesor
    fx[3][5] = "()"  # ICI2222-1 con el "()" de las ayudantías
    return fx


def _fx_p():
    fx = pf_fixture()
    fx[2][5] = ""
    return fx


def _fx_t():
    fx = pf_fixture()
    fx[2][5] = "ANA, CARLA"
    fx[6][3], fx[6][4], fx[6][5] = "ICI1111-1", "TALLER", "ANA, CARLA"
    return fx


# --- runTestsPF l. 5743-5756 ---


def test_runtests_recursos_y_conflictos(legacy_js):
    r = _rec(pf_fixture())
    py = [
        r["tieneDisponibilidad"], r["siglaPorNombre"]["ANA"],
        bool(r["disponibilidad"][14].get("A")), bool(r["disponibilidad"][4].get("A")),
        conflictos(r, "ICI1111-01", 0, 14), len(conflictos(r, "ICI1111-01", 0, 4)) > 0,
        conflictos(r, "ICI4444-01", 34, 0), conflictos(r, "ICI3333-01", 4, 1),
        "AYUDANTIA" not in ACTIVIDADES_CON_PROFESOR,
    ]
    assert py == [True, "A", True, False, [], True, ["ANA ya hace clases ahí (ICI1111-01)"], [], True]
    js = _vivo(legacy_js, _js_rec(pf_fixture()),
               "[r.tieneDisponibilidad, r.siglaPorNombre['ANA'], !!r.disponibilidad[14]['A'], "
               "!!r.disponibilidad[4]['A'], m.pfConflictos_(r, 'ICI1111-01', 0, 14), "
               "m.pfConflictos_(r, 'ICI1111-01', 0, 4).length > 0, m.pfConflictos_(r, 'ICI4444-01', 34, 0), "
               "m.pfConflictos_(r, 'ICI3333-01', 4, 1), m.PF_ACTIVIDADES_CON_PROFESOR['AYUDANTIA'] === undefined]")
    assert py == js


# --- runTestsPF l. 5809-5822: profesor vacío ---


def test_runtests_profesor_vacio(legacy_js):
    rs, r = _rec(_fx_sin()), _rec(pf_fixture())
    falsa = {"entradasPorParalelo": {"X-01": [{"actividad": "AYUDANTIA", "profesor": "()"}]}}
    py = [
        profesor_del_paralelo(rs, "ICI1111-01")["sinProfesor"], profesor_del_paralelo(rs, "ICI2222-01")["sinProfesor"],
        profesor_del_paralelo(r, "ICI1111-01"), conflictos(rs, "ICI1111-01", 0, 4),
        profesor_del_paralelo(falsa, "X-01")["sinProfesor"],
    ]
    assert py == [True, True, {"profesores": ["ANA"], "sinProfesor": False, "porActividad": {"CATEDRA": ["ANA"]}},
                  [], False]
    js = _vivo(legacy_js, _js_rec(_fx_sin()) + " var rs = r; " + _js_rec(pf_fixture()),
               "[m.pfProfesorDelParalelo_(rs, 'ICI1111-01').sinProfesor, m.pfProfesorDelParalelo_(rs, 'ICI2222-01').sinProfesor, "
               "m.pfProfesorDelParalelo_(r, 'ICI1111-01'), m.pfConflictos_(rs, 'ICI1111-01', 0, 4), "
               f"m.pfProfesorDelParalelo_({a_js(falsa)}, 'X-01').sinProfesor]")
    _igual_js(py, js)


# --- runTestsPF l. 6206-6242: profesor supuesto, sin sigla ---


def test_runtests_profesor_supuesto(legacy_js):
    rp, r = _rec(_fx_p()), _rec(pf_fixture())
    py = [
        conflictos(rp, "ICI1111-01", 0, 4), conflictos(rp, "ICI1111-01", 0, 4, "ANA"),
        conflictos(rp, "ICI1111-01", 0, 14, "CARLA"), conflictos(rp, "ICI1111-01", 0, 4, "CARLA"),
        conflictos(rp, "ICI1111-01", 0, 34, "ANA"), len(conflictos(r, "ICI1111-01", 0, 4, "CARLA")) > 0,
        [puede_en_bloque(rp, "ANA", 0), puede_en_bloque(rp, "CARLA", 0), puede_en_bloque(rp, "NADIE", 0)],
        sigla_de_profesor(rp, "B"), [p["sigla"] for p in lista_profesores(rp)],
        [nombre_comparable("  María   Gónzaléz "), nombre_comparable("juana nuñez")],
        [puede_en_bloque(rp, "PEDRO SIN SIGLA", 0), puede_en_bloque(rp, "PEDRO SIN SIGLA", 4)],
        conflictos(rp, "ICI1111-01", 0, 4, "PEDRO SIN SIGLA"), sigla_de_profesor(rp, "Aná"),
        puede_en_bloque({"tieneDisponibilidad": False}, "ANA", 0),
    ]
    assert py == [
        [], ["ANA no está disponible en ese bloque"], [], ["CARLA ya hace clases ahí (ICI3333-01)"],
        ["ANA ya hace clases ahí (ICI4444-01)"], True, [True, False, True], "B", ["A", "B", "C"],
        ["MARIA GONZALEZ", "JUANA NUÑEZ"], [True, True], [], "A", None,
    ]
    js = _vivo(legacy_js, _js_rec(_fx_p()) + " var rp = r; " + _js_rec(pf_fixture()),
               "[m.pfConflictos_(rp, 'ICI1111-01', 0, 4), m.pfConflictos_(rp, 'ICI1111-01', 0, 4, 'ANA'), "
               "m.pfConflictos_(rp, 'ICI1111-01', 0, 14, 'CARLA'), m.pfConflictos_(rp, 'ICI1111-01', 0, 4, 'CARLA'), "
               "m.pfConflictos_(rp, 'ICI1111-01', 0, 34, 'ANA'), m.pfConflictos_(r, 'ICI1111-01', 0, 4, 'CARLA').length > 0, "
               "[m.pfPuedeEnBloque_(rp, 'ANA', 0), m.pfPuedeEnBloque_(rp, 'CARLA', 0), m.pfPuedeEnBloque_(rp, 'NADIE', 0)], "
               "m.pfSiglaDeProfesor_(rp, 'B'), m.pfListaProfesores_(rp).map(function (p) { return p.sigla; }), "
               "[m.pfNombreComparable_('  María   Gónzaléz '), m.pfNombreComparable_('juana nuñez')], "
               "[m.pfPuedeEnBloque_(rp, 'PEDRO SIN SIGLA', 0), m.pfPuedeEnBloque_(rp, 'PEDRO SIN SIGLA', 4)], "
               "m.pfConflictos_(rp, 'ICI1111-01', 0, 4, 'PEDRO SIN SIGLA'), m.pfSiglaDeProfesor_(rp, 'Aná'), "
               "m.pfPuedeEnBloque_({ tieneDisponibilidad: false }, 'ANA', 0)]")
    assert py == js


# --- runTestsPF l. 6423-6456: profesores por actividad y taller ---


def test_runtests_profesores_por_actividad(legacy_js):
    rt = _rec(_fx_t())
    ent = [{"paralelo": "ICI1111-01", "actividad": "CATEDRA"}, {"paralelo": "ICI1111-01", "actividad": "TALLER"},
           {"paralelo": "ICI1111-02", "actividad": "CATEDRA"}, {"paralelo": "ICI2222-01", "actividad": "CATEDRA"},
           {"paralelo": "ICI3333-01", "actividad": "CATEDRA"}]
    py = [
        profesores_de_clase("(ANA)", "AYUDANTIA", False),
        [profesores_de_clase("ANA, BETO", a, True) for a in ("CATEDRA", "TALLER", "LABORATORIO")],
        profesores_de_clase("ANA", "TALLER", True), profesores_de_clase("ANA, BETO", "CATEDRA", False),
        [profesor_del_paralelo(rt, "ICI1111-01")["porActividad"], rt["profesorEnBloque"]["7|CARLA"],
         rt["profesorEnBloque"].get("7|ANA")],
        conflictos(rt, "ICI1111-01", 7, 4),
        paralelos_con_taller(ent, {"ICI3333": {"TALLER": 2}}),
    ]
    assert py == [[], [["ANA"], ["BETO"], ["ANA"]], ["ANA"], ["ANA", "BETO"],
                  [{"CATEDRA": ["ANA"], "TALLER": ["CARLA"]}, ["ICI1111-01"], None],
                  ["CARLA ya hace clases ahí (ICI3333-01)"],
                  {"ICI1111-01": True, "ICI1111-02": True, "ICI3333-01": True}]
    js = _vivo(legacy_js, _js_rec(_fx_t()),
               "[m.pfProfesoresDeClase_('(ANA)', 'AYUDANTIA', false), "
               "['CATEDRA', 'TALLER', 'LABORATORIO'].map(function (a) { return m.pfProfesoresDeClase_('ANA, BETO', a, true); }), "
               "m.pfProfesoresDeClase_('ANA', 'TALLER', true), m.pfProfesoresDeClase_('ANA, BETO', 'CATEDRA', false), "
               "[m.pfProfesorDelParalelo_(r, 'ICI1111-01').porActividad, r.profesorEnBloque['7|CARLA'], "
               "r.profesorEnBloque['7|ANA'] === undefined ? null : 'x'], "
               "m.pfConflictos_(r, 'ICI1111-01', 7, 4), "
               f"m.pfParalelosConTaller_({a_js(ent)}, {{ ICI3333: {{ TALLER: 2 }} }})]")
    _igual_js(py, js)


# --- pfRecursos_ completo, con el orden de las claves ---


def _fx_siglas_numericas():
    """Siglas «10», «2» y «B»: en JS las claves numéricas van primero y en orden."""
    fx = pf_fixture()
    for i, (s, n) in enumerate([("B", "BETO"), ("10", "ANA"), ("2", "carla"), ("", "SIN SIGLA"), ("X", "")]):
        while len(fx) <= i + 2:
            fx.append([""] * 18)
        fx[i + 2][16], fx[i + 2][17] = s, n
    fx[2][13], fx[3][13], fx[4][13] = "10, 2", " b , 10 ,, ", "2"
    fx[5][14] = "x, 10"
    return fx


GRILLAS = {
    "fixture": pf_fixture,
    "sin_profesor": _fx_sin,
    "taller": _fx_t,
    "siglas_numericas": _fx_siglas_numericas,
}


@pytest.mark.parametrize("nombre", sorted(GRILLAS))
@pytest.mark.parametrize("horas", [None, {"ICI3333": {"TALLER": "2"}, "ICI2222": {"TALLER": 0}}])
def test_recursos_completos_como_node(legacy_js, nombre, horas):
    datos = GRILLAS[nombre]()
    original = copy.deepcopy(datos)
    cat = construir_catalogo(datos, config_por_defecto())
    cat_antes = copy.deepcopy(cat)
    py = construir_recursos(datos, cat, horas)
    assert datos == original and cat == cat_antes  # el motor no muta lo que recibe
    _igual_js(py, _vivo(legacy_js, _js_rec(datos, horas), "r"))


def test_recursos_sin_columnas_de_disponibilidad(legacy_js):
    fx = pf_fixture()
    fx[1][13] = fx[1][14] = fx[1][16] = ""
    py = _rec(fx)
    assert py["tieneDisponibilidad"] is False and py["siglaPorNombre"] == {}
    _igual_js(py, _vivo(legacy_js, _js_rec(fx), "r"))
    assert conflictos(py, "ICI1111-01", 0, 4) == []


def test_lista_profesores_orden(legacy_js):
    fx = _fx_siglas_numericas()
    fx[5][16], fx[5][17] = "Z", "ANA"  # nombre repetido: el sort estable deja el orden de for…in
    py = lista_profesores(_rec(fx))
    _igual_js(py, _vivo(legacy_js, _js_rec(fx), "m.pfListaProfesores_(r)"))
    assert [p["sigla"] for p in py] == ["10", "Z", "B", "2"]


# --- funciones pequeñas, en vivo ---

TEXTOS = ["ANA", "  ana , beto ", "()", " () , ANA, , ()", "", None, 12, "A,B,C", " ANA﻿, BETO",
          "Ñuñez,José"]


def test_profesores_de_clase_como_node(legacy_js):
    casos = [(t, a, c) for t in TEXTOS for a in ("CATEDRA", "TALLER", "LABORATORIO", "AYUDANTIA", "catedra",
                                              "toString") for c in (True, False)]
    py = [profesores_de_clase(t, a, c) for t, a, c in casos]
    js = legacy_js(f"{a_js(casos)}.map(function (x) {{ return m.pfProfesoresDeClase_(x[0], x[1], x[2]); }})")
    assert py == js


def test_nombre_comparable_y_columnas_como_node(legacy_js):
    nombres = ["  María   Gónzaléz ", "juana nuñez", "ÑANDÚ", "Ño", "a  b\tc", "Ångström",
               "çé ü", "straße", "", None, 7, "\u0000x", "Ǆ ǅ", "ﬁn"]
    enc = ["", "disponibilidad", " Disponibilidad Agregados ", "SIGLA", "Profesor", 3]
    iniciales = ["a, b ,,c", "", None, " x ", "ñ,Ñ", 10]
    py = [[nombre_comparable(n) for n in nombres],
          [buscar_columna(enc, t) for t in ("Disponibilidad", "Disponibilidad Agregados", "sigla", "profesor", "3", "no")],
          [separar_iniciales(c) for c in iniciales]]
    js = legacy_js(
        f"[{a_js(nombres)}.map(function (n) {{ return m.pfNombreComparable_(n); }}), "
        f"['Disponibilidad', 'Disponibilidad Agregados', 'sigla', 'profesor', '3', 'no'].map(function (t) {{ "
        f"return m.pfBuscarColumna_({a_js(enc)}, t); }}), "
        f"{a_js(iniciales)}.map(function (c) {{ return m.pfSepararIniciales_(c); }})]")
    assert py == js


def test_paralelos_con_taller_como_node(legacy_js):
    ent = [{"paralelo": "ICI1111-01", "actividad": "TALLER", "replica": True},
           {"paralelo": "ICI1111-02", "actividad": "CATEDRA"},
           {"paralelo": "ICI2222-01", "actividad": "TALLER"},
           {"paralelo": "ICI2222-02", "actividad": "AYUDANTIA"},
           {"paralelo": "ICI3333-01", "actividad": "CATEDRA"},
           {"paralelo": "ICI4444-01", "actividad": "CATEDRA"},
           {"paralelo": "constructor-01", "actividad": "CATEDRA"},
           {"paralelo": "10-01", "actividad": "CATEDRA"}]
    for horas in [None, {}, {"ICI1111": {"TALLER": 1}}, {"ICI3333": {"TALLER": "2"}, "ICI4444": {"TALLER": "0"}},
                  {"ICI3333": {"TALLER": True}, "ICI4444": {"TALLER": None}}, {"ICI3333": "x", "10": {"TALLER": 1}}]:
        py = paralelos_con_taller(ent, horas)
        _igual_js(py, legacy_js(f"m.pfParalelosConTaller_({a_js(ent)}, {a_js(horas)})"))


def test_otros_en():
    mapa = {"3|ANA": ["A-01", "B-01", "A-01", "C-01", "B-01"]}
    assert otros_en(mapa, "3|ANA", "A-01") == ["B-01", "C-01"]
    assert otros_en(mapa, "4|ANA", "A-01") == []


def test_profesor_del_paralelo_sin_recursos(legacy_js):
    assert profesor_del_paralelo(None, "X-01") == {"profesores": [], "sinProfesor": False, "porActividad": {}}
    _igual_js(profesor_del_paralelo(None, "X-01"), legacy_js("m.pfProfesorDelParalelo_(null, 'X-01')"))


def test_claves_del_prototipo_no_se_reproducen():
    r = _rec(pf_fixture())
    with pytest.raises(NotImplementedError):
        conflictos(r, "constructor", 0, 4)
    with pytest.raises(NotImplementedError):
        profesor_del_paralelo(r, "hasOwnProperty")


# --- escenario B: lo que necesita la Sesión 10 (G-09 y G-10) ---

ESCENARIO_B = FIXTURES / "escenario-b"


def _horario_b():
    return json.loads((ESCENARIO_B / "horario.json").read_text(encoding="utf-8"))


def _cfg_b():
    param = json.loads((ESCENARIO_B / "config.json").read_text(encoding="utf-8"))
    cfg = config_por_defecto()
    cfg["semilla"], cfg["ventanaIdeal"], cfg["usarBusquedaLocal"] = param["semilla"], param["ventanaIdeal"], True
    return cfg


_JS_B = ("var fs = require('fs'); var H = JSON.parse(fs.readFileSync('fixtures/escenario-b/horario.json', 'utf8')); "
         "var P = JSON.parse(fs.readFileSync('fixtures/escenario-b/config.json', 'utf8')); "
         "var c = m.pfConfigPorDefecto(); c.semilla = P.semilla; c.ventanaIdeal = P.ventanaIdeal; c.usarBusquedaLocal = true; "
         "var cat = m.pfConstruirCatalogo_(H, c); var r = m.pfRecursos_(H, cat);")


def test_escenario_b_recursos_y_conflictos_como_node(legacy_js, esperado):
    """Como ``generar-esperados.js`` arma G-09/G-10: ``pfRecursos_(HORARIO, con.cat)`` sin horasMallas."""
    h = _horario_b()
    rec = construir_recursos(h, construir_catalogo(h, _cfg_b()))
    py_conf = [conflictos(rec, "CCC3003-01", 1, d) for d in range(35)]
    js = _vivo(legacy_js, _JS_B,
               "{ recursos: r, conflictos: Array.from({ length: 35 }, function (_, d) { "
               "return m.pfConflictos_(r, 'CCC3003-01', 1, d); }), "
               "prof: m.pfProfesorDelParalelo_(r, 'CCC3003-01'), lista: m.pfListaProfesores_(r) }")
    _igual_js(rec, js["recursos"])
    assert py_conf == js["conflictos"]
    _igual_js(profesor_del_paralelo(rec, "CCC3003-01"), js["prof"])
    _igual_js(lista_profesores(rec), js["lista"])
    # Los conflictos que G-09 y G-10 muestran salen de aquí, sin la clave protegida (la agrega pfSugerencias_).
    for g in ("G-09", "G-10"):
        for s in esperado(g)["resultado"]:
            assert s["idDesde"] == 1
            assert [t for t in s["conflictos"] if "clave protegida" not in t] == py_conf[s["idHasta"]]
    assert any(py_conf), "el escenario B debe tener algún conflicto de profesor"


# --- barrido completo contra Node: conflictos, disponibilidad y profesor de cada paralelo ---


def _fx_lab_dividido():
    """ICI1111-01 en S1 (cátedra) y S2 (laboratorio) en Lu 1-2, ambos con ANA: los avisos no se repiten."""
    fx = pf_fixture()
    fx[2][8:13] = ["ICI1111-1", "LABORATORIO", "ANA", "S2", 30]
    return fx


def _fx_sin_disp_con_siglas():
    """Tabla sigla/profesor sin columnas de disponibilidad: nadie «no está disponible»."""
    fx = pf_fixture()
    fx[1][13] = fx[1][14] = ""
    return fx


def _fx_replica_y_ayudantia():
    fx = _fx_t()
    fx[4][8:13] = ["ICI2222-1", "AYUDANTIA", "CARLA", "S2", 30]
    fx[7][3:8] = ["ICI4444-1", "TALLER", "BETO, ANA", "S1", 30]
    return fx


BARRIDO = dict(GRILLAS, lab_dividido=_fx_lab_dividido, sin_disp_con_siglas=_fx_sin_disp_con_siglas,
               replica_y_ayudantia=_fx_replica_y_ayudantia, sin_profesor_p=_fx_p)
SUPUESTOS = [None, "", "ANA", "CARLA", "Aná, beto", "PEDRO SIN SIGLA", "()"]
NOMBRES = ["ANA", "ana", "Aná", "BETO", "B", "C", "CARLA", "NADIE", "", "10", "2", "carla"]


@pytest.mark.parametrize("nombre", sorted(BARRIDO))
def test_barrido_como_node(legacy_js, nombre):
    datos = BARRIDO[nombre]()
    cat = construir_catalogo(datos, config_por_defecto())
    rec = construir_recursos(datos, cat, {"ICI2222": {"TALLER": 1}})
    paralelos = cat["paralelos"]
    py = {
        "conflictos": [[[conflictos(rec, p, d, h, s) for h in range(35)] for s in SUPUESTOS]
                       for p in paralelos for d in cat["bloquesPorParalelo"][p] + [33]],
        "puede": [[puede_en_bloque(rec, n, b) for b in range(35)] for n in NOMBRES],
        "sigla": [sigla_de_profesor(rec, n) for n in NOMBRES],
        "prof": [profesor_del_paralelo(rec, p) for p in paralelos + ["NADA-01"]],
        "lista": lista_profesores(rec),
    }
    js = _vivo(legacy_js, _js_rec(datos, {"ICI2222": {"TALLER": 1}}) +
               f" var S = {a_js(SUPUESTOS)}.map(function (s) {{ return s === null ? undefined : s; }}); var N = {a_js(NOMBRES)};",
               "{ conflictos: [].concat.apply([], cat.paralelos.map(function (p) { "
               "return cat.bloquesPorParalelo[p].concat([33]).map(function (d) { return S.map(function (s) { "
               "return Array.from({ length: 35 }, function (_, h) { return m.pfConflictos_(r, p, d, h, s); }); }); }); })), "
               "puede: N.map(function (n) { return Array.from({ length: 35 }, function (_, b) { return m.pfPuedeEnBloque_(r, n, b); }); }), "
               "sigla: N.map(function (n) { return m.pfSiglaDeProfesor_(r, n); }), "
               "prof: cat.paralelos.concat(['NADA-01']).map(function (p) { return m.pfProfesorDelParalelo_(r, p); }), "
               "lista: m.pfListaProfesores_(r) }")
    _igual_js(py, js)
    if nombre == "lab_dividido":
        assert conflictos(rec, "ICI1111-01", 0, 4) == ["ANA no está disponible en ese bloque"]
        assert conflictos(rec, "ICI1111-01", 0, 34) == ["ANA ya hace clases ahí (ICI4444-01)"]
    if nombre == "sin_disp_con_siglas":
        assert rec["tieneDisponibilidad"] is False and rec["siglaPorNombre"]
        assert conflictos(rec, "ICI1111-01", 0, 4) == []


def test_el_profesor_de_la_hoja_manda_sobre_el_supuesto():
    r = _rec(pf_fixture())
    assert conflictos(r, "ICI1111-01", 0, 4, "CARLA") == ["ANA no está disponible en ese bloque"]


def test_bloque_de_origen_con_igualdad_estricta(legacy_js):
    """``it.bloque !== bloqueDesde``: ``true`` no es el bloque 1 ni ``false`` el 0 (en Python, ``True == 1``)."""
    fx = pf_fixture()
    casos = [("ICI2222-01", True, 0), ("ICI1111-01", False, 4), ("ICI1111-01", 0.0, 4), ("ICI1111-01", "0", 4)]
    py = [conflictos(_rec(fx), p, d, h) for p, d, h in casos]
    assert py[:2] == [[], []] and py[2] == ["ANA no está disponible en ese bloque"]
    assert py == _vivo(legacy_js, _js_rec(fx), f"{a_js(casos)}.map(function (c) {{ return m.pfConflictos_(r, c[0], c[1], c[2]); }})")


def test_lista_profesores_por_unidades_utf16(legacy_js):
    """El emoji (sustitutos ``\\ud83d…``) va antes que ``Ａ`` (``\\uff21``) en JS; en Python, después."""
    fx = pf_fixture()
    fx[2][17], fx[3][17], fx[4][17] = "ＡNA", "😀BETO", "CARLA"
    py = lista_profesores(_rec(fx))
    assert [p["sigla"] for p in py] == ["C", "B", "A"]
    _igual_js(py, _vivo(legacy_js, _js_rec(fx), "m.pfListaProfesores_(r)"))
