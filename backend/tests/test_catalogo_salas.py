"""Paridad de las salas → motor.catalogo.salas. HANDOFF §4.1 R-CAT-04, §4.6, B-09, B-19.

pfSalas_ (l. 4333), pfEsMarcaA3_ (l. 4358), pfColumnasReplica_ (l. 580).
"""

from __future__ import annotations

import pytest
from apoyo import a_js, json_js, pf_fixture

from motor.catalogo import columnas_de_sala, columnas_replica, es_marca_a3, salas
from motor.config import config_por_defecto

# Misma forma que la grilla «salas como en la planilla» de runTestsPF (l. 5963), con
# nombres y capacidades inventados: esa grilla parece usar salas reales y no se copia.
GRILLA_TIPO_PLANILLA = [
    ["xx", "", "", "ZZ 9-1", "capac: 41", "", "", "", "ZZ 8-4", "ORION", "capc: 17", "", ""],
    ["", "", "Bloque", "Curso", "Actividad", "Profesores", "Sala", "Est",
     "Curso", "Actividad", "Profesores", "Tipo Sala", "Est"],
]


def cfg(**extra):
    return {**config_por_defecto(), **extra}


# --- asertos de runTestsPF ---

def test_runtests_salas_del_fixture():
    fx = pf_fixture()  # l. 5961
    assert salas(fx, columnas_de_sala(fx)) == [
        {"columna": 3, "nombre": "S1", "capacidad": 30, "marcas": [], "genesis": False},
        {"columna": 8, "nombre": "S2", "capacidad": 30, "marcas": [], "genesis": False}]


def test_salas_tipo_planilla_capc_y_marca():
    g = GRILLA_TIPO_PLANILLA  # equivalente inventado de l. 5963-5966
    assert salas(g, columnas_de_sala(g)) == [
        {"columna": 3, "nombre": "ZZ 9-1", "capacidad": 41, "marcas": [], "genesis": False},
        {"columna": 8, "nombre": "ZZ 8-4", "capacidad": 17, "marcas": ["ORION"], "genesis": False}]


def test_runtests_genesis():
    fx = pf_fixture()  # l. 6398-6401
    fx[0][10] = "GENESIS"
    assert [[s["nombre"], s["capacidad"], s["genesis"]] for s in salas(fx, columnas_de_sala(fx))] == [
        ["S1", 30, False], ["S2", 30, True]]


def test_runtests_marca_a3():
    assert [es_marca_a3(t) for t in ("A3*", "*", "a3", "ZZ 9-1", "A30")] == [True, True, True, False, False]  # l. 6465, con una sala inventada
    fx = pf_fixture()  # l. 6466-6467
    fx[0][3] = ""
    fx[2][6] = "A3*"
    fx[3][6] = "ORION"  # l. 6467 usa otro nombre; aquí uno inventado
    assert salas(fx, [3])[0]["nombre"] == "ORION"


def test_runtests_columnas_replica():
    assert columnas_replica(pf_fixture(), cfg(salasReplica={"S2": "S1"})) == {"replica": {8: 3}, "real": {3: 8}}  # l. 6388


# --- comparación en vivo con Node ---

MARCAS = ["A3*", "*", "a3", "A30", "A3_", "A3é", "A3 grande", "A3-B", " a3", "B A3", "A3 ", "ſ3", "", None, 3, "A",
          "a3\n", "Á3", "A３"]


def test_es_marca_a3_igual_a_node(legacy_js):
    js = legacy_js(f"{a_js(MARCAS)}.map(function(t){{return m.pfEsMarcaA3_(t)}})")
    assert [es_marca_a3(t) for t in MARCAS] == js


def _grillas_de_salas():
    base = pf_fixture()
    variantes = [base, GRILLA_TIPO_PLANILLA, [], [[], base[1]], [None, base[1]]]
    for fila1 in (
        ["", "", "", "", "CAPAC:12", "nombre", "otra", "genesis", "", "Cap.  : 7x", "cap", "capacidad 9", "x", "y"],
        ["", "", "", "cap:1", "cap:2", "A", "B", "C", "ſcap: 3", "CAPK: 4", "cap : 5", "cap:٣", "cap: 0099"],
        ["", "", "", "cap: 99999999999999999999", "", "", "", "", "cap: 9007199254740993"],
        ["", "", "", 30, True, None, "s", "", "  ", "\t", "capa", "cap:", "c a p: 1"],
    ):
        g = [list(f) if f else f for f in base]
        g[0] = fila1
        variantes.append(g)
    sin_nombre = [list(f) for f in base]
    sin_nombre[0] = ["", "", "", "", "capac: 30", "", "", "", "", "", "", "", ""]
    sin_nombre[2][6] = "A3"
    sin_nombre[3][6] = "*X"
    sin_nombre[4][6] = ""
    sin_nombre[4].append("x")
    sin_nombre[5][6] = "A30"
    variantes.append(sin_nombre)
    return variantes


def test_salas_igual_a_node(legacy_js):
    grillas = _grillas_de_salas()
    js = legacy_js("[" + ",".join(f"m.pfSalas_({a_js(g)}, m.pfColumnasDeSala_({a_js(g)}))" for g in grillas) + "]")
    assert [json_js(salas(g, columnas_de_sala(g))) for g in grillas] == [json_js(x) for x in js]


REPLICAS = [
    None, {}, {"S2": "S1"}, {"S1": "S1"}, {"s2": "  s1 "}, {"S9": "S1"}, {"S2": "S1", "S1": "S2"},
    {"S2": "S1", "s 2": "S2"}, {"IBC 2-B": "IBC 2-C"}, {"10": "S1", "2": "S2", "S1": "10"},
]


@pytest.mark.parametrize("mapa", REPLICAS, ids=lambda m: str(m))
def test_columnas_replica_igual_a_node(legacy_js, mapa):
    base = pf_fixture()
    nombres = [list(f) for f in base]
    nombres[0][3] = "10"
    nombres[0][8] = "S  2"
    for g in (base, nombres):
        if mapa is None:
            js = legacy_js(f"m.pfColumnasReplica_({a_js(g)})")
            py = columnas_replica(g)
        else:
            js = legacy_js(f"m.pfColumnasReplica_({a_js(g)}, Object.assign(m.pfConfigPorDefecto(), {{salasReplica: {a_js(mapa)}}}))")
            py = columnas_replica(g, cfg(salasReplica=mapa))
        assert json_js(py) == json_js(js)


# Segunda revisión de la Sesión 5 (H5): salasReplica viene de la configuración del
# usuario. Si no es un objeto, ``for (var r in mapa)`` recorre los índices de una
# lista o de un texto, y nada en un número o un bool; antes aquí lanzaba TypeError.
MAPAS_NO_OBJETO = [["S2", "S1"], ["1", "0"], "10", "1", 5, True, 0, "", False, [], ["1", None]]


@pytest.mark.parametrize("mapa", MAPAS_NO_OBJETO, ids=lambda m: repr(m))
def test_columnas_replica_mapa_que_no_es_objeto(legacy_js, mapa):
    g = pf_fixture()
    g[0][3] = "0"  # salas llamadas como los índices, para que for…in encuentre algo
    g[0][8] = "1"
    js = legacy_js(f"m.pfColumnasReplica_({a_js(g)}, Object.assign(m.pfConfigPorDefecto(), {{salasReplica: {a_js(mapa)}}}))")
    assert json_js(columnas_replica(g, cfg(salasReplica=mapa))) == json_js(js)
