"""Cambios (Sesión 11): G-11, G-12 (``salasLibres``) y los asertos de runTestsPF de PF_Mover y PF_Nuevo.

Todo sale del motor Python. G-11 se arma como ``tools/paridad/generar-esperados.js``
(l. 132-166), pero la clase se mueve con ``mover_en_grilla`` de Python y se recalcula todo
con la verificación completa (``simulacion_completa``, R-MOV-06), no con la estimación
incremental (aviso 5 de la revisión de la Sesión 10).
"""

from __future__ import annotations

import pytest

from apoyo import json_js, pf_fixture
from apoyo_movimientos import escenario_b
from motor.cambios import (fila_de_bloque, id_bloque_de_fila, mover_en_grilla, nombres_salas, offsets_a_limpiar,
                           offsets_a_mover, paralelos_sin_horario, propuesta_nuevo, salas_libres, siguiente_numero,
                           simulacion_completa, simular_completo, validar_origen)
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.fotografia import codificar_fotografia
from motor.metricas import razones


def _config(extra: dict) -> dict:
    cfg = config_por_defecto()
    cfg.update(extra)
    return cfg


def _escenario(grilla, prediccion, extra, busqueda_local, replicas):
    s = simulacion_completa(grilla, prediccion, _config(extra), busqueda_local, replicas)
    return s, razones(s["catalogo"], s["ocupacion"], s["estado"], s["config"])


def _resumen_g11(antes, despues, r_despues):
    a, d = antes["resumen"], despues["resumen"]
    return {
        "despues": {"alumnosConChoque": d["alumnosConChoque"], "choques": d["choques"],
                    "ventanasPorAlumno": d["ventanasPorAlumno"], "desbalance": d["desbalance"],
                    "fo": r_despues["foTotal"], "razones": r_despues,
                    "fotografia": codificar_fotografia(despues["fotografia"])},
        "delta": {"alumnosConChoque": d["alumnosConChoque"] - a["alumnosConChoque"],
                  "ventanasPorAlumno": d["ventanasPorAlumno"] - a["ventanasPorAlumno"],
                  "desbalance": d["desbalance"] - a["desbalance"]},
    }


# --- G-11 ---


def test_g11_verificacion_completa(esperado):
    h, p, extra = escenario_b()
    e = esperado("G-11")
    ent = e["entradas"]
    col = h[0].index(ent["sala"])
    desde, hasta = fila_de_bloque(h, ent["desde"]), fila_de_bloque(h, ent["hasta"])
    movida, nota, formatos = mover_en_grilla(h, {"fila": desde, "columna": col}, hasta, col, ent["paralelo"],
                                             _config(extra), nombres_salas(h))
    assert (nota, formatos) == ("", [[desde + 1, col + 1, hasta + 1, col + 1]])
    resultado = {}
    for clave, bl in (("conMejoraLocal", True), ("sinMejoraLocal", False)):
        antes, _ = _escenario(h, p, extra, bl, ent["replicas"])
        despues, r = _escenario(movida, p, extra, bl, ent["replicas"])
        resultado[clave] = _resumen_g11(antes, despues, r)
    assert resultado == e["resultado"]
    assert json_js(resultado) == json_js(e["resultado"])  # también el orden de las claves


def test_g11_no_muta_la_grilla(esperado):
    h, p, extra = escenario_b()
    antes = json_js(h)
    col = h[0].index("S3")
    mover_en_grilla(h, {"fila": fila_de_bloque(h, 1), "columna": col}, fila_de_bloque(h, 14), col, "CCC3003-01")
    simular_completo(h, p, _config(extra), True, 1)
    assert json_js(h) == antes


# --- G-12 (solo salasLibres; combinaciones es de la Sesión 12) ---


def test_g12_salas_libres(esperado):
    h, _, extra = escenario_b()
    e = esperado("G-12")
    ent = e["entradas"]["salasLibres"]
    r = salas_libres(h, fila_de_bloque(h, ent["bloque"]), -1, ent["estudiantes"], _config(extra))
    assert r == e["resultado"]["salasLibres"]
    assert json_js(r) == json_js(e["resultado"]["salasLibres"])


# --- runTestsPF l. 5967-5981 (salas para mover) ---


def test_runtests_fila_y_salas_libres():
    fx = pf_fixture()
    assert fila_de_bloque(fx, 14) == 7
    assert fila_de_bloque(fx, 20) == -1
    assert [[s["nombre"], s["misma"], s["cabe"]] for s in salas_libres(fx, 7, 3, 25)] == \
        [["S1", True, True], ["S2", False, True]]
    assert [s["nombre"] for s in salas_libres(fx, 2, 3, 25)] == ["S2"]
    assert salas_libres(fx, 7, 8, 40)[1]["cabe"] is False


def test_runtests_offsets():
    vacio = ["", "", "", "", ""]
    assert offsets_a_mover(vacio, vacio) == [0, 1, 2, 4]
    assert offsets_a_mover(["", "", "", "", "=X"], vacio) == [0, 1, 2]
    assert offsets_a_limpiar(vacio, ["", "", "", "", "=X"]) == [4]
    assert offsets_a_mover(vacio, ["", "=Y", "", "", ""]) == [0, 2, 4]


def test_runtests_validar_origen():
    fx = pf_fixture()
    assert validar_origen(fx, {"paralelo": "ICI1111-01", "fila": 3, "columna": 4}) == {"fila": 2, "columna": 3, "desde": 0}
    assert "error" in validar_origen(fx, {"paralelo": "ICI9999-01", "fila": 3, "columna": 4})


def test_runtests_id_bloque_de_fila():
    fx = pf_fixture()
    assert [id_bloque_de_fila(f) for f in fx] == [-1, -1, 0, 1, 4, 34, 7, 14]
    assert id_bloque_de_fila(None) == -1


# --- runTestsPF l. 6327-6346 (paralelo nuevo) ---


def test_runtests_paralelo_nuevo():
    cfg = config_por_defecto()
    catalogo = construir_catalogo(pf_fixture(), cfg)
    assert [siguiente_numero("ICI2222", [1, 2], catalogo), siguiente_numero("ICI2222", [], catalogo),
            siguiente_numero("ICI2222", [7], catalogo), siguiente_numero("ICI9999", [], catalogo)] == [3, 3, 8, 1]
    prop = propuesta_nuevo(pf_fixture(), catalogo, "ICI1111-01")
    assert [[c["bloque"], c["actividad"], c["salaOrigen"], c["sugerida"], [s["nombre"] for s in c["opciones"]]]
            for c in prop] == [["Lu 1 - 2", "CATEDRA", "S1", 9, ["S2"]]]
    fx_lab = pf_fixture()
    fx_lab[2][8] = "ICI1111-1"
    fx_lab[2][9] = "LABORATORIO"  # Lu 1-2 en S1 y S2: no queda sala
    prop_lab = propuesta_nuevo(fx_lab, construir_catalogo(fx_lab, cfg), "ICI1111-01")
    assert [[c["bloque"], len(c["opciones"]), c["sugerida"]] for c in prop_lab] == \
        [["Lu 1 - 2", 0, None], ["Lu 1 - 2", 0, None]]
    assert paralelos_sin_horario([["ICI2222-1"], ["ICI2222-2"], ["ICI2222-5"], ["ICI2222-3"], ["ICI1111-4"], [""]],
                                 "ICI2222", catalogo) == \
        [{"texto": "ICI2222-3", "numero": 3}, {"texto": "ICI2222-5", "numero": 5}]


# --- runTestsPF l. 6394-6395 y 6402 (réplicas y Génesis) ---


def test_runtests_salas_libres_replica_y_genesis():
    cfg_r = config_por_defecto()
    cfg_r["salasReplica"] = {"S2": "S1"}
    assert [s["nombre"] for s in salas_libres(pf_fixture(), 2, 3, 25, cfg_r)] == []
    assert [s["nombre"] for s in salas_libres(pf_fixture(), 2, 3, 25)] == ["S2"]
    fx_g = pf_fixture()
    fx_g[0][10] = "GENESIS"
    assert [[x["nombre"], x["genesis"]] for x in salas_libres(fx_g, 7, -1, 10)] == [["S1", False], ["S2", True]]


@pytest.mark.parametrize("id_raro", [35, float("nan"), "14", None, 14.5])
def test_fila_de_bloque_ids_raros(id_raro):
    assert fila_de_bloque(pf_fixture(), id_raro) == -1


def test_fila_de_bloque_menos_uno_es_el_encabezado():
    """[OBS] La fila 1 (encabezados) no es un bloque: su id es −1, así que buscar −1 la encuentra."""
    assert fila_de_bloque(pf_fixture(), -1) == 1
    assert fila_de_bloque(pf_fixture(), 14.0) == 7


def test_paralelos_sin_horario_con_numero_nan_h8():
    """[OBS, H8] Con un número que no es número («-X» → ``NaN``) el comparador no es un orden y
    el estándar no fija el resultado: Node 22 da otro. Se fija el de V8 14.6 (Node 26.13),
    comprobado a mano; la comparación en vivo (test_cambios_vivo.py) no incluye este caso."""
    from motor.cambios import paralelos_sin_horario
    cat = construir_catalogo(pf_fixture(), config_por_defecto())
    v = [["ICI1111-4"], ["ICI1111-7"], ["ICI1111-10"], ["ICI1111-X"], ["ICI1111-00"]]
    assert paralelos_sin_horario(v, "ICI1111", cat) == [
        {"texto": "ICI1111-00", "numero": "00"}, {"texto": "ICI1111-4", "numero": 4},
        {"texto": "ICI1111-7", "numero": 7}, {"texto": "ICI1111-10", "numero": 10},
        {"texto": "ICI1111-X", "numero": "0X"}]
