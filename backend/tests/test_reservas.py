"""Reservas como bloqueo de sala (V-21, Sesión RC4; specs/reservas-bloqueo/SPEC.md).

Los esperados están calculados a mano en el SPEC (casos A a F). El modo antiguo tiene su
paridad en ``test_diagnosticos_vivo.py`` y ``test_ediciones_vivo.py``. Datos inventados.
"""

from __future__ import annotations

import copy

import pytest

from apoyo_diagnosticos import escenario_diag_py, grilla_diagnosticos
from motor.cambios import (deshacer, eliminar_fuera, eliminar_reservas, eliminar_varios, id_bloque_de_fila,
                           salas_libres, trabajo_inicial)
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.diagnosticos import (BLOQUEOS_DE_SALA, bloqueos_de_sala, fuera_de_planilla, grupos_de_bloqueos, info_salas,
                                tipo_fuera)
from motor.exportar import ocupacion_de_salas

S1, S2, S3 = 3, 8, 13
LU_1, LU_3, MA_1, MA_3 = 2, 3, 4, 5  # filas de la grilla
DECANATO = "RESERVADO DECANATO"
PRED = [["alumno", "asignaturas"], [1, "AAA1001, BBB2002"], [2, "AAA1001"]]
CONFIGS = {
    "con lista": {"asignaturasSemestre": ["AAA1001", "BBB2002"]},
    "sin listas": {},
    "por paralelo": {"paralelosCursos": ["AAA1001-01", "BBB2002-01"], "exigirParaleloEnCursos": True},
    "v09": {"asignaturasSemestre": ["AAA1001", "BBB2002"], "modoNormalizacion": "v09"},
}


def _clase(curso="", actividad="", sala=""):
    return [curso, actividad, "", sala, ""]


def _fila(dia, bloque, *salas):
    return [f"{dia} {bloque}", "", bloque, *(x for s in salas for x in s)]


def _grilla():
    return [
        ["", "", "", *_clase("S1"), *_clase("S2"), *_clase("S3")],
        ["", "", "", *(["Curso", "Actividad", "Profesores", "Sala", "Est."] * 3)],
        _fila("Lu", "1 - 2", _clase("AAA1001-1", "CATEDRA"), _clase(DECANATO), _clase()),
        _fila("Lu", "3 - 4", _clase("AAA1001-1", "AYUDANTIA", "A3*"), _clase("reserva taller"), _clase("PEDIDA SALA")),
        _fila("Ma", "1 - 2", _clase("CLAVE PROTEGIDA"), _clase(), _clase(DECANATO)),
        _fila("Ma", "3 - 4", _clase("RESERV"), _clase("BBB2002-1", "LABORATORIO"), _clase("BBB2002-1", "LABORATORIO")),
    ]


def _cfg(caso="con lista", **extra):
    return {**config_por_defecto(), **CONFIGS[caso], **extra}


def _ocupacion(h, cfg):
    cat = construir_catalogo(h, cfg)
    return ocupacion_de_salas(h, cat, info_salas(h, cat), cfg)


def _trabajo(h=None, caso="con lista"):
    return trabajo_inicial(h or _grilla(), PRED, _cfg(caso), 1, False)


def _libres(h, fila):
    return [s["nombre"] for s in salas_libres(h, fila, None, None, _cfg())]


# --- A. Qué bloquea ---


@pytest.mark.parametrize("caso", CONFIGS)
def test_a_bloquea_toda_reserva_con_cualquier_configuracion(caso):
    h, cfg = _grilla(), _cfg(caso)
    cat = construir_catalogo(h, cfg)
    assert bloqueos_de_sala(cat, h, info_salas(h, cat)) == [
        {"fila": LU_1, "columna": S2, "bloque": 0, "sala": "S2", "texto": DECANATO},
        {"fila": LU_3, "columna": S2, "bloque": 1, "sala": "S2", "texto": "reserva taller"},
        {"fila": MA_1, "columna": S3, "bloque": 7, "sala": "S3", "texto": DECANATO},
        {"fila": MA_3, "columna": S1, "bloque": 8, "sala": "S1", "texto": "RESERV"},
    ]
    fuera = fuera_de_planilla(cat, h, "v21")
    assert list(fuera) == ([] if caso == "sin listas" else ["PEDIDA SALA"])


def test_a_una_reserva_excluida_por_paralelo_tambien_es_un_bloqueo():
    h, cfg = _grilla(), _cfg("por paralelo")
    g = fuera_de_planilla(construir_catalogo(h, cfg), h)[DECANATO]
    assert g["motivo"] == "paralelo"
    assert tipo_fuera(g, cfg) == "Paralelos que no están en CursosYProfes"  # el modo antiguo no cambia
    assert tipo_fuera(g, cfg, "v21") == BLOQUEOS_DE_SALA


def test_a_una_fila_sin_bloque_valido_no_cuenta():
    h = _grilla() + [_fila("Xx", "1 - 2", _clase(DECANATO), _clase(), _clase()), None, []]
    cat = construir_catalogo(h, _cfg())
    assert len(bloqueos_de_sala(cat, h, info_salas(h, cat))) == 4


def test_a_los_espacios_de_los_extremos_no_cuentan():
    """Revisión RC4, H1: el texto es el de ``texto`` (sin espacios en los extremos), también en la ocupación."""
    h = _grilla()
    h[LU_1][S2], h[MA_1][S1] = "  RESERVADO DECANATO ", " CLAVE PROTEGIDA "
    grupos = grupos_de_bloqueos(h)
    assert list(grupos) == [DECANATO, "reserva taller", "RESERV"] and len(grupos[DECANATO]["celdas"]) == 2
    assert _ocupacion(h, _cfg())["filas"] == TABLA


def test_a_grupos_por_texto_exacto():
    h = _grilla()
    h[LU_1][S3] = "reservado decanato"
    grupos = grupos_de_bloqueos(h)
    assert list(grupos) == [DECANATO, "reservado decanato", "reserva taller", "RESERV"]
    assert grupos[DECANATO] == {"texto": DECANATO, "motivo": "reserva", "curso": "", "celdas": [
        {"fila": LU_1, "columna": S2, "bloque": 0}, {"fila": MA_1, "columna": S3, "bloque": 7}]}
    assert all(tipo_fuera(g, _cfg(), "v21") == BLOQUEOS_DE_SALA for g in grupos.values())


@pytest.mark.parametrize("semilla", [1, 2, 3, 4, 5, 6])
def test_a_cada_excluida_esta_en_una_sola_lista(semilla):
    h, pred, extra = grilla_diagnosticos(semilla)
    cat = escenario_diag_py(h, pred, extra)["cat"]
    fuera, reservas = fuera_de_planilla(cat, h, "v21"), grupos_de_bloqueos(h)
    assert reservas and not set(fuera) & set(reservas)
    celdas = [(c["fila"], c["columna"]) for gs in (fuera, reservas) for g in gs.values() for c in g["celdas"]]
    assert sorted(celdas) == sorted((e["fila"], e["columna"]) for e in cat["excluidas"])


# --- B. Ocupación exportada ---

TABLA = [
    ["Lu 1 - 2", "AAA1001-01 cátedra", "Reservada", ""],
    ["Lu 3 - 4", "AAA1001-01 ayudantía · A3", "Reservada", "PEDIDA SALA"],
    ["Ma 1 - 2", "CLAVE PROTEGIDA", "", "Reservada"],
    ["Ma 3 - 4", "Reservada", "BBB2002-01 laboratorio", "BBB2002-01 laboratorio"],
]


@pytest.mark.parametrize("caso", ["con lista", "por paralelo", "v09"])
def test_b_ocupacion_exportada(caso):
    h = _grilla()
    antes = copy.deepcopy(h)
    assert _ocupacion(h, _cfg(caso)) == {"encabezado": ["Bloque", "S1", "S2", "S3"], "filas": TABLA}
    assert h == antes


def test_b_sin_listas_la_reserva_sale_como_reservada_y_no_como_clase():
    h, cfg = _grilla(), _cfg("sin listas")
    assert DECANATO[:-2] + "-TO" in construir_catalogo(h, cfg)["paralelos"]  # pregunta 4 del SPEC
    t = _ocupacion(h, cfg)["filas"]
    assert [f[2] for f in t] == [f[2] for f in TABLA] and t[2][3] == "Reservada"


def test_b_bloques_en_orden_y_solo_los_de_la_grilla():
    h = _grilla()
    h[2:] = reversed(h[2:])
    assert _ocupacion(h, _cfg())["filas"] == TABLA


def test_b_excluidas_invalidas_y_clase_sin_tipo_no_se_pierden():
    h = _grilla()
    h[LU_1][S3], h[MA_1][S2], h[LU_1][S1 + 1] = "ZZZ9999-1", "FIN100-1401", ""
    t = _ocupacion(h, _cfg("v09"))["filas"]
    assert t[0] == ["Lu 1 - 2", "AAA1001-01", "Reservada", "ZZZ9999-1"]
    assert t[2][2] == "FIN100-1401"


def test_b_una_actividad_desconocida_sale_con_su_nombre():
    h = _grilla()
    h[LU_1][S1 + 1] = "Seminario"
    assert _ocupacion(h, _cfg())["filas"][0][1] == "AAA1001-01 seminario"


def test_b_una_fila_con_bloque_del_prototipo_no_rompe_la_tabla():
    """P-01: «Lu constructor» da un id de texto, que no se puede ordenar con los demás ni es un bloque."""
    h = _grilla() + [_fila("Lu", "constructor", _clase(DECANATO), _clase(), _clase())]
    assert _ocupacion(h, _cfg())["filas"] == TABLA


@pytest.mark.parametrize("semilla", [1, 2, 3, 4, 5, 6])
def test_b_una_celda_vacia_es_una_sala_libre(semilla):
    h, pred, extra = grilla_diagnosticos(semilla)
    e = escenario_diag_py(h, pred, extra)
    o = ocupacion_de_salas(h, e["cat"], info_salas(h, e["cat"]), e["cfg"])
    filas = sorted((id_bloque_de_fila(f), i) for i, f in enumerate(h) if i and id_bloque_de_fila(f) != -1)
    assert len(o["filas"]) == len(filas)
    for fila, (_, i) in zip(o["filas"], filas):
        vacias = {n for n, x in zip(o["encabezado"][1:], fila[1:]) if not x}
        si = info_salas(h, e["cat"])
        assert vacias >= {si[s["columna"] - 1]["nombre"] for s in salas_libres(h, i, None, None, e["cfg"])}
        assert all(not h[i][c] for c, s in si.items() if s["nombre"] in vacias)


# --- C y D. Borrar en lote ---


@pytest.mark.parametrize("caso", CONFIGS)
def test_c_borrar_una_reserva_libera_sus_salas_y_se_deshace(caso):
    t = _trabajo(caso=caso)
    t["grilla"][LU_1][S2:S2 + 5] = [DECANATO, "CATEDRA", "ANA", "S2", 10]
    antes = copy.deepcopy(t)
    assert _libres(t["grilla"], LU_1) == ["S3"] and _libres(t["grilla"], MA_1) == ["S2"]
    n = eliminar_reservas(t, [DECANATO])
    assert t == antes
    assert n["pendientes"] == [{
        "tipo": "eliminarVarios", "verificado": None,
        "celdas": [{"fila": 3, "columna": 9, "paralelo": DECANATO}, {"fila": 5, "columna": 14, "paralelo": DECANATO}],
        "limpiar": [[3, 9], [5, 14]], "texto": "Se eliminan de la grilla 2 reservas de sala (RESERVADO DECANATO)"}]
    assert n["grilla"][LU_1][S2:S2 + 5] == ["", "", "", "S2", ""]  # la celda Sala se queda
    assert sorted(_libres(n["grilla"], LU_1)) == ["S2", "S3"] and sorted(_libres(n["grilla"], MA_1)) == ["S2", "S3"]
    assert n["grilla"][LU_3] == t["grilla"][LU_3] and n["grilla"][MA_3] == t["grilla"][MA_3]
    assert (n["fotografia"], n["estado"], n["bloquesFoto"]) == (t["fotografia"], t["estado"], t["bloquesFoto"])
    assert deshacer(n) == antes


def test_c_texto_con_una_y_con_mas_de_cuatro():
    assert eliminar_reservas(_trabajo(), ["RESERV"])["pendientes"][0]["texto"] == \
        "Se eliminan de la grilla 1 reserva de sala (RESERV)"
    h = _grilla()
    h[LU_1][S3], h[MA_1][S2] = "RESERVA X", "RESERVA Y"
    n = eliminar_reservas(_trabajo(h), [DECANATO, "reserva taller", "RESERV", "RESERVA X", "RESERVA Y"])
    assert n["pendientes"][0]["texto"] == ("Se eliminan de la grilla 6 reservas de sala "
                                           "(RESERVADO DECANATO, reserva taller, RESERV, RESERVA X…)")
    assert grupos_de_bloqueos(n["grilla"]) == {}


def test_c_sin_marcados_o_con_lo_que_no_es_reserva_no_hace_nada():
    t = _trabajo()
    for marcados in ([], ["RESERVADO OTRO"], ["PEDIDA SALA"], ["AAA1001-1"]):
        assert eliminar_reservas(t, marcados) == t
    n = eliminar_reservas(t, [DECANATO])
    assert eliminar_reservas(n, [DECANATO]) == n  # los grupos salen de la grilla de ahora


def test_d_reservas_y_cursos_en_un_solo_cambio():
    t, cfg = _trabajo(), _cfg()
    g = t["grilla"]
    grupos = {**fuera_de_planilla(construir_catalogo(g, cfg), g, "v21"), **grupos_de_bloqueos(g)}
    n = eliminar_varios(t, grupos, [DECANATO, "PEDIDA SALA"])
    (cambio,) = n["pendientes"]
    assert cambio["texto"] == ("Se eliminan de la grilla 1 curso que no están en la planilla (PEDIDA SALA) y 2 reservas "
                               "de sala (RESERVADO DECANATO)")
    assert cambio["limpiar"] == [[3, 9], [5, 14], [4, 14]] and deshacer(n) == t


def test_d_el_borrado_antiguo_sigue_igual():
    n = eliminar_fuera(_trabajo(), _cfg(), [DECANATO])
    assert n["pendientes"][0]["texto"] == \
        "Se eliminan de la grilla 1 curso que no están en la planilla (RESERVADO DECANATO)"


# --- E y F. Réplica y bloque en dos filas ---


def _con_replica(*celdas_s3):
    h = _grilla()
    for f, t in zip((LU_1, LU_3, MA_1, MA_3), celdas_s3):
        h[f][S3:S3 + 5] = _clase(t, "CATEDRA" if t.startswith("AAA") else "")
    return _ocupacion(h, _cfg(salasReplica={"S3": "S1"}))


def test_e_la_replica_que_solo_repite_no_sale():
    r = _con_replica("AAA1001-01", "", "CLAVE PROTEGIDA", "RESERVADO ICI")  # S1: RESERV, también reservada
    assert r["encabezado"] == ["Bloque", "S1", "S2"]
    assert r["filas"] == [f[:3] for f in TABLA]


@pytest.mark.parametrize("propia, sale", [("RESERVADO ICI", "Reservada"), ("BBB2002-1", "BBB2002-01"),
                                          ("PEDIDA SALA", "PEDIDA SALA")])
def test_e_la_replica_con_algo_propio_sale(propia, sale):
    r = _con_replica("", propia, "", "")
    assert r["encabezado"] == ["Bloque", "S1", "S2", "S3"]
    assert [f[3] for f in r["filas"]] == ["", sale, "", ""]


def test_f_un_bloque_en_dos_filas_junta_las_dos():
    h = _grilla() + [_fila("Lu", "1 - 2", _clase(DECANATO), _clase("reservado ICI"), _clase())]
    r = _ocupacion(h, _cfg())
    assert r["filas"][0] == ["Lu 1 - 2", "AAA1001-01 cátedra\nReservada", "Reservada", ""]
    assert r["filas"][1:] == TABLA[1:]
    h[-1][S1], h[-1][S2], h[-1][S3] = "", "", DECANATO  # una celda vacía no agrega una línea
    assert _ocupacion(h, _cfg())["filas"][0] == ["Lu 1 - 2", "AAA1001-01 cátedra", "Reservada", "Reservada"]
