"""Paridad de la lectura de la grilla y del catálogo → motor.catalogo. HANDOFF §4.1 R-CAT.

pfNormalizarDia_ (l. 163), pfColumnasDeSala_ (l. 213), pfValidarColumnas_ (l. 229),
pfLetraColumna_ (l. 254), pfConstruirCatalogo_ (l. 272), pfIdsBloques_ (l. 597).
Las comparaciones en vivo miran el JSON con orden (``json_js``), no solo la igualdad.
"""

from __future__ import annotations

import copy
import json

import pytest
from apoyo import FIXTURES, a_js, json_js, pf_fixture

from motor.catalogo import (
    columnas_de_sala,
    construir_catalogo,
    ids_bloques,
    letra_columna,
    normalizar_dia,
    validar_columnas,
)
from motor.config import config_por_defecto
from motor.constantes import BLOQUES, BLOQUES_POR_DIA, BLOQUES_TEXTO, DIAS, DIAS_TEXTO, TOTAL_BLOQUES, TOTAL_DIAS


def cfg(**extra):
    return {**config_por_defecto(), **extra}


# --- constantes (PF_Todo.gs:28-37) ---

def test_constantes_iguales_a_node(legacy_js):
    js = legacy_js("[PF_DIAS, PF_DIAS_TEXTO, PF_BLOQUES, PF_BLOQUES_TEXTO, PF_TOTAL_DIAS, PF_BLOQUES_POR_DIA, PF_TOTAL_BLOQUES]"
                   .replace("PF_", "m.PF_"))
    py = [dict(DIAS), list(DIAS_TEXTO), dict(BLOQUES), list(BLOQUES_TEXTO), TOTAL_DIAS, BLOQUES_POR_DIA, TOTAL_BLOQUES]
    assert json_js(py) == json_js(js)


def test_pf_fixture_igual_a_node(legacy_js):
    assert json_js(pf_fixture()) == json_js(legacy_js("m.pfFixture_()"))


# --- asertos de runTestsPF ---

def test_runtests_catalogo_del_fixture():
    catalogo = construir_catalogo(pf_fixture(), config_por_defecto())
    assert catalogo["bloquesPorParalelo"]["ICI4444-01"] == [34]  # l. 5721
    assert len(catalogo["asignaturas"]) == 4  # l. 5726
    assert len(catalogo["cursoParalelos"]["ICI2222"]) == 2  # l. 5727
    assert catalogo["excluidas"] == []  # l. 6107


def test_runtests_dos_bloques():
    fix = pf_fixture()  # l. 5824-5829
    fix[6][3:8] = ["ICI1111-1", "CATEDRA", "ANA", "S1", 30]
    assert construir_catalogo(fix, config_por_defecto())["bloquesPorParalelo"]["ICI1111-01"] == [0, 7]


def test_runtests_forma_de_la_grilla():
    assert validar_columnas(pf_fixture()) == []  # l. 5840
    roto = pf_fixture()
    del roto[1][7]  # l. 5842: a S1 le falta Est
    assert len(columnas_de_sala(roto)) == 1
    assert len(validar_columnas(roto)) > 0
    assert [letra_columna(i) for i in (0, 3, 26, 122)] == ["A", "D", "AA", "DS"]  # l. 5845


def test_runtests_asignaturas_del_semestre():
    fx = pf_fixture()  # l. 6100-6106
    fx[7][8] = "RESERVADA POR ADMINISTRACION PUBLI"
    cat = construir_catalogo(fx, cfg(asignaturasSemestre=["ICI1111", "ICI2222", "ICI3333", "ICI9999"]))
    assert sorted(cat["asignaturas"]) == ["ICI1111", "ICI2222", "ICI3333"]
    assert [[e["texto"], e["fila"], e["columna"]] for e in cat["excluidas"]] == [
        ["ICI4444-1", 5, 3], ["RESERVADA POR ADMINISTRACION PUBLI", 7, 8]]


def test_runtests_paralelos_de_cursos():
    c = cfg(asignaturasSemestre=["ICI1111", "ICI2222", "ICI3333", "ICI4444"],  # l. 6120-6131
            paralelosCursos=["ICI1111-01", "ICI2222-01", "ICI3333-01", "ICI4444-01"])
    cat = construir_catalogo(pf_fixture(), c)
    assert cat["cursoParalelos"]["ICI2222"] == ["ICI2222-01"]
    assert [[e["paralelo"], e["motivo"]] for e in cat["excluidas"]] == [["ICI2222-02", "paralelo"]]
    c["exigirParaleloEnCursos"] = False
    assert construir_catalogo(pf_fixture(), c)["excluidas"] == []


def test_runtests_ids_bloques():
    assert ids_bloques(["Ju 7 - 8", "Ju 7-8", "Xx 1 - 2", "Lu 99"]) == {24: True}  # l. 6262


def test_runtests_replicas_en_el_catalogo():
    fx = pf_fixture()  # l. 6386-6393
    fx[2][8] = "ICI1111-1"
    fx[2][9] = "CATEDRA"
    cat = construir_catalogo(fx, cfg(salasReplica={"S2": "S1"}))
    assert [[e["columna"], e["replica"]] for e in cat["entradas"] if e["paralelo"] == "ICI1111-01"] == [
        [3, False], [8, True]]
    assert cat["bloquesPorParalelo"]["ICI1111-01"] == [0]


# --- comparación en vivo con Node ---

def _comparar_catalogos(legacy_js, casos):
    """Cada caso: (grilla, extras de config o None para pasar undefined)."""
    expr = "[" + ",".join(
        "(function(){try{return m.pfConstruirCatalogo_(%s,%s)}catch(e){return {error:e.constructor.name+': '+e.message}}})()"
        % (a_js(g), "undefined" if c is None else f"Object.assign(m.pfConfigPorDefecto(),{a_js(c)})")
        for g, c in casos
    ) + "]"
    esperados = legacy_js(expr)
    for (grilla, extra), js in zip(casos, esperados):
        try:
            py = construir_catalogo(copy.deepcopy(grilla), None if extra is None else cfg(**extra))
        except TypeError as e:
            py = {"error": "TypeError: " + str(e)}
        assert json_js(py) == json_js(js), (grilla, extra)


def test_escenario_b_igual_a_node(legacy_js):
    horario = json.loads((FIXTURES / "escenario-b" / "horario.json").read_text(encoding="utf-8"))
    config = json.loads((FIXTURES / "escenario-b" / "config.json").read_text(encoding="utf-8"))
    extra = {k: v for k, v in config.items() if k in config_por_defecto() or k in ("asignaturasSemestre", "paralelosCursos")}
    cat = construir_catalogo(horario, cfg(**extra))
    assert len(cat["paralelos"]) == 7 and len(cat["entradas"]) == 13
    _comparar_catalogos(legacy_js, [(horario, extra), (horario, None)])


def _variantes():
    base = pf_fixture()

    def con(*cambios):
        g = copy.deepcopy(base)
        for i, j, v in cambios:
            g[i][j] = v
        return g

    sin_actividad = copy.deepcopy(base)
    sin_actividad[1][9] = "Tema"
    suelta = copy.deepcopy(base)
    suelta[1].insert(7, "Extra")
    corto = copy.deepcopy(base)
    corto[3] = corto[3][:4]
    corto[4] = None
    corto[5] = []
    return [
        ([], None), ([[]], None), ([None, None], None), (base[:1], None), (base[:2], None),
        (base, None), (base, {}),
        (sin_actividad, None), (suelta, None), (corto, None),
        (con((2, 0, "lu 1 - 2"), (3, 0, "LU 3 - 4"), (4, 0, "L")), None),
        (con((2, 2, "1-2"), (3, 2, "3 -4"), (4, 2, " 9 - 10 "), (5, 2, None)), None),
        (con((3, 2, "constructor"), (4, 2, "__proto__"), (5, 2, "toString")), None),
        (con((3, 2, "constructor"), (6, 8, "ICI1111-1"), (7, 3, "ICI1111-1"), (7, 2, "valueOf")), None),
        (con((2, 3, "constructor-")), None),
        (con((2, 3, "constructor-01")), None),
        (con((2, 3, "toString-1")), {"asignaturasSemestre": ["ICI2222"]}),
        (con((2, 3, "1234567-"), (3, 3, "99-1234")), None),
        (con((2, 3, "ICI1111-1 "), (6, 8, " ICI1111-01")), None),
        (con((2, 4, "cátedra"), (2, 5, "  ana  "), (2, 6, None)), None),
        (con((7, 3, "CLAVE PROTEGIDA"), (7, 8, "ABC")), None),
        (con((2, 8, "ICI1111-1")), {"salasReplica": {"S2": "S1"}}),
        (con((2, 8, "ICI1111-2")), {"salasReplica": {"S2": "S1"}}),
        (base, {"salasReplica": {"S1": "S1"}}),
        (base, {"salasReplica": {"s 2": " S1 ", "S9": "S1", "S1": "S2"}}),
        (base, {"salasReplica": None}),
        (base, {"asignaturasSemestre": []}),
        (base, {"asignaturasSemestre": ["ICI1111", "constructor"], "paralelosCursos": ["ICI1111-01"]}),
        (base, {"paralelosCursos": ["ICI2222-02"], "exigirParaleloEnCursos": "no"}),
        (base, {"paralelosCursos": ["ICI2222-02"], "exigirParaleloEnCursos": 0}),
        # Revisión de la Sesión 5 (H1): un número en la lista es la misma clave que su texto en JS.
        (con((2, 3, "1234567-01")), {"asignaturasSemestre": [1234567, "ICI2222"]}),
        (con((2, 3, "1234567-01")), {"asignaturasSemestre": [1234567.0, "ICI2222"]}),
    ]


def test_casos_limite_iguales_a_node(legacy_js):
    _comparar_catalogos(legacy_js, _variantes())


def test_paralelo_proto_no_se_reproduce():
    g = pf_fixture()
    g[2][3] = "__proto__-"
    with pytest.raises(NotImplementedError):
        construir_catalogo(g)


ETIQUETAS = [
    ["Ju 7 - 8", "Ju 7-8", "Xx 1 - 2", "Lu 99"],
    ["lu 1-2", "Vi 13 - 14", "Vi 13 -14", "Vi13-14", "Ma 3 - 4", "Mi 5  -  6", "Mi 5 - - 6"],
    ["Lu constructor", "Ma __proto__", "Mi  hasOwnProperty", "Ju 1 - 2", "Vi 7 - 8"],
    [None, "", 3, "LU 1 - 2", "Lu", "Lu 1 - 2 - 3"],
    [], None, "Ju 7 - 8", ["Vi 13 - 14", "Lu 1 - 2", "Mi 9-10", "Lu 1 - 2"],
    # Revisión de la Sesión 5 (H2): sin .length (objeto, número, bool) JS no recorre nada.
    {"Ju 7 - 8": 1}, 5, True,
]


@pytest.mark.parametrize("etiquetas", ETIQUETAS)
def test_ids_bloques_igual_a_node(legacy_js, etiquetas):
    assert json_js(ids_bloques(etiquetas)) == json_js(legacy_js(f"m.pfIdsBloques_({a_js(etiquetas)})"))


def test_letra_y_dia_iguales_a_node(legacy_js):
    indices = list(range(0, 1000)) + [16383, 18277, 18278]
    js = legacy_js(f"{a_js(indices)}.map(m.pfLetraColumna_)")
    assert [letra_columna(i) for i in indices] == js
    dias = ["Lu 1 - 2", "lu", "L", "", None, " Ma ", "Mié", "😀a", "a😀", 7, True, "﻿Ju 1"]
    js = legacy_js(f"{a_js(dias)}.map(function(d){{return m.pfNormalizarDia_(d)}})")
    assert json_js([normalizar_dia(d) for d in dias]) == json_js(js)


def test_validar_columnas_igual_a_node(legacy_js):
    casos = [g for g, _ in _variantes()[:10]]
    fila = ["", "", "B"] + ["Curso", "Actividad", "P", "S", "E"] * 30
    fila[3 + 5 * 28 + 1] = "otra"
    fila.insert(50, "x")
    casos.append([[], fila])
    js = legacy_js("[" + ",".join(f"m.pfValidarColumnas_({a_js(g)})" for g in casos) + "]")
    assert [validar_columnas(g) for g in casos] == js
    js = legacy_js("[" + ",".join(f"m.pfColumnasDeSala_({a_js(g)})" for g in casos) + "]")
    assert [columnas_de_sala(g) for g in casos] == js
