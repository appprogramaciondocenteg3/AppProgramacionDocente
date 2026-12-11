"""Exportar (Sesión 12, parte C): ResumenHorarios, la tabla de horarios y la semana.

runTestsPF (PF_Todo.gs l. 6446-6470) y comparación en vivo con Node: ``pfColumnasResumen_``
y ``pfTextosResumen_`` con ``legacy_js``; ``tablaHorarios``, ``gruposParaExportar``,
``semanaComoTabla`` y ayudantes con ``legacy_diagnosticos``, para varias selecciones.
"""

from __future__ import annotations

import pytest

from apoyo import a_js, json_js, pf_fixture
from apoyo_diagnosticos import escenario_diag_js, escenario_diag_py, grilla_diagnosticos
from apoyo_movimientos import escenario_b
from motor.catalogo import numero_columna, salas
from motor.config import config_por_defecto
from motor.diagnosticos import info_salas
from motor.exportar import (HORAS, audiencias_tabla, carreras_tabla, codigo_tabla, columnas_resumen,
                            grupos_para_exportar, semana_como_tabla, tabla_horarios, textos_resumen)

# --- runTestsPF (l. 6446-6470) ---


def test_runtests_resumen_horarios():
    cfg = config_por_defecto()
    fx = pf_fixture()
    fx[3][8], fx[3][9], fx[3][11] = "ICI1111-1", "CATEDRA", "S2"
    assert textos_resumen(fx, ["ICI1111-1", "ICI2222-2", "NADA-1"], ["CATEDRA", "AYUDANTIA"], cfg) == \
        [["Lu 1 - 2 (S1)\nLu 3 - 4 (S2)", ""], ["Ma 1 - 2 (S2)", ""], ["", ""]]
    fx = pf_fixture()
    fx[2][3], fx[2][4], fx[2][6] = "ICI1111-1", "CATEDRA", "A3*"
    assert textos_resumen(fx, ["ICI1111-1"], ["CATEDRA"], cfg)[0][0].split("\n")[0] == \
        "Lu 1 - 2 (" + salas(fx, [3])[0]["nombre"] + "/A3)"


def test_numero_columna(legacy_js):
    casos = ["A", "d", "AA", "DO", "ZZZ", "AAAA", "", "A1", " A", "ß", None, 5, "Z\n"]
    assert [numero_columna(x) for x in casos] == legacy_js(f"{a_js(casos)}.map(m.pfNumeroColumna_)")


@pytest.mark.parametrize("semilla", [1, 2, 3, 6])
def test_resumen_horarios_en_vivo(semilla, legacy_js):
    h, _, extra = grilla_diagnosticos(semilla, salas=6)
    cfg = config_por_defecto()
    cfg.update(extra)
    codigos = sorted({str(f[c]) for f in h[2:] for c in range(3, 33, 5) if f[c]}) + ["nada-1", ""]
    acts = ["CATEDRA", "ayudantia", "TALLER", "LABORATORIO", "OTRA"]
    js = legacy_js(f"[m.pfColumnasResumen_({a_js(h)}, {a_js(cfg)}), "
                   f"m.pfTextosResumen_({a_js(h)}, {a_js(codigos)}, {a_js(acts)}, {a_js(cfg)})]")
    assert [columnas_resumen(h, cfg), textos_resumen(h, codigos, acts, cfg)] == js


# --- tabla de horarios y semana, contra el navegador ---

_SELECCIONES = [
    {"asignaturas": "todas"},
    {"asignaturas": "dos", "campos": {"LAB": True, "PROF": True, "SALA": True, "TIPOSALA": True, "MAIL": True}},
    {"profesores": {"ANA": "ANA", "BETO": True}, "campos": {"PROF": True, "MAIL": True}},
    {"salas": "dos", "campos": {"UNA": True, "SALA": True}},
    {"asignaturas": "dos", "profesores": {"CARLA": "CARLA"}, "salas": {"A3": True}, "fuentes": {"AS": False}},
    {"asignaturas": "dos", "profesores": {"DANI": "DANI"}, "combinacion": True},
    {"asignaturas": "una", "paralelo_movido": True, "combinacion": True},
    {"profesores": {"ELSA": "ELSA"}, "paralelo_asignado": True, "fuentes": {"PROF": False},
     "campos": {"UNA": True, "PROF": True}},
]


def _seleccion(base, cat, si):
    s = dict(base)
    asig = sorted(cat["asignaturas"])
    s["asignaturas"] = {"todas": {a: True for a in asig}, "dos": {asig[1]: True, asig[3]: True},
                        "una": {asig[0]: True}}.get(base.get("asignaturas"), {})
    if base.get("salas") == "dos":
        cols = sorted(si)
        s["salas"] = {str(cols[0]): True, str(cols[2]): True}
    if base.get("combinacion"):
        s["combinacion"] = {"paralelos": {p: True for p in cat["paralelos"][::2]}}
    if base.get("paralelo_movido"):
        s["paralelo_movido"] = cat["paralelos"][1]
    if base.get("paralelo_asignado"):
        s["paralelo_asignado"] = cat["paralelos"][2]
    return s


_DIRECTORIO = [{"nombre": "Ana", "correo": "ana@ejemplo.test"}, {"nombre": "BETO", "correo": "beto@ejemplo.test"},
               {"nombre": "carla", "correo": ""}, {"nombre": "ANA", "correo": "ana2@ejemplo.test"}]

_JS = """
vista.asignaturas = __S.asignaturas || {}; vista.profesores = __S.profesores || {}; vista.salas = __S.salas || {};
vista.combinacion = __S.combinacion || null;
Object.assign(fuentesTabla, __S.fuentes || {}); Object.assign(camposTabla, __S.campos || {});
mov = __S.paralelo_movido ? { paralelo: __S.paralelo_movido } : null;
asig = __S.paralelo_asignado ? { id: __S.paralelo_asignado } : null;
D.directorio = __DIR;
var asigs = catalogo.asignaturas.concat(['ZNO0000']);
[tablaHorarios(), gruposParaExportar(), semanaComoTabla(), catalogo.paralelos.map(codigoTabla),
 asigs.map(carrerasTabla), asigs.map(audienciasTabla), HORAS]
"""


def _comparar(h, pred, extra, legacy_diagnosticos):
    e = escenario_diag_py(h, pred, extra)
    cat, rec, cfg = e["cat"], e["rec"], e["cfg"]
    si = info_salas(h, cat)
    todos = []
    for base in _SELECCIONES:
        s = _seleccion(base, cat, si)
        py = [tabla_horarios(h, cat, rec, cfg, si, s, _DIRECTORIO),
              grupos_para_exportar(tabla_horarios(h, cat, rec, cfg, si, s, _DIRECTORIO), s),
              semana_como_tabla(h, cat, rec, si, s), [codigo_tabla(p) for p in cat["paralelos"]],
              [carreras_tabla(cfg, a) for a in cat["asignaturas"] + ["ZNO0000"]],
              [audiencias_tabla(cfg, a) for a in cat["asignaturas"] + ["ZNO0000"]], list(HORAS)]
        codigo = escenario_diag_js(h, pred, extra) + _JS.replace("__S", "S").replace("__DIR", a_js(_DIRECTORIO))
        js = legacy_diagnosticos("var S = " + a_js(s) + ";" + codigo, vista={"carreras": {}, "combinacion": None,
                                                                             "asignaturas": {}, "profesores": {},
                                                                             "salas": {}})
        assert json_js(py) == json_js(js), base
        todos.append(py)
    return todos


@pytest.mark.parametrize("semilla", [1, 2, 3, 4])
def test_tablas_en_vivo(semilla, legacy_diagnosticos):
    h, pred, extra = grilla_diagnosticos(semilla)
    todos = _comparar(h, pred, extra, legacy_diagnosticos)
    # que las selecciones no queden vacías: filas en la tabla y clases en la semana
    assert all(any(g["filas"] for g in py[0]) for py in todos[:4])
    assert all(any(c for f in py[2]["filas"] for c in f[1:]) for py in todos[:4])


def test_tablas_escenario_b_en_vivo(legacy_diagnosticos):
    h, pred, extra = escenario_b()
    _comparar(h, pred, dict(extra, semestresAsignaturas={"AAA1001": "2", "BBB2002": "Infinity", "CCC3003": "Infinity"}),
              legacy_diagnosticos)
