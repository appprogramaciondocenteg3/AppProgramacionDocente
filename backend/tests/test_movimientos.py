"""Movimientos (Sesión 10): G-09, G-10 y los asertos de runTestsPF sobre PF_Delta.

Todo sale del motor Python (catálogo, fotografía, estado y recursos de Python), con las
mismas llamadas que ``tools/paridad/generar-esperados.js`` (l. 120-129) y que runTestsPF.
"""

from __future__ import annotations

import json

import pytest

from apoyo import json_js, pf_fixture
from apoyo_movimientos import escenario_b, escenario_py
from motor.catalogo import construir_catalogo, ocupacion_completa, ocupacion_desde_fotografia
from motor.config import config_por_defecto
from motor.fotografia import construir_fotografia, cursos_por_alumno
from motor.metricas import estado_desde_fotografia, metricas_alumno
from motor.movimientos import (aplicar_movimiento, bloques_con_movimiento, bloques_del_paralelo, cambios_desde_foto,
                               choques_del_paralelo, choques_por_bloque, comparar_sugerencias,
                               conflictos_del_bloque, conflictos_del_paralelo, contexto, mejor_destino,
                               metricas_tras_mover, ordenar_sugerencias, preparar_movimiento,
                               resumen_tras_movimiento, sugerencia_mejora, sugerencias)
from motor.recursos import construir_recursos
from motor.resumen import armar_resumen

MATRICULA = [["rut", "asignaturas"], [1, "ICI1111, ICI2222"], [2, "ICI1111, ICI3333"],
             [3, "ICI2222, ICI4444"], [4, "ICI1111, ICI2222, ICI3333, ICI4444"]]  # pfMatriculaFixture_


# --- G-09 y G-10 ---


@pytest.mark.parametrize("g, reubicar", [("G-09", False), ("G-10", True)])
def test_g09_g10_sugerencias(esperado, g, reubicar):
    h, p, extra = escenario_b()
    e = esperado(g)
    assert e["entradas"]["reubicar"] is reubicar and e["entradas"]["usarBusquedaLocal"] is True
    py = escenario_py(h, p, dict(extra, usarBusquedaLocal=True))
    s = sugerencias(py["est"], py["ctx"], e["entradas"]["paralelo"], e["entradas"]["desde"], e["entradas"]["limite"],
                    {"reubicar": reubicar})
    assert s == e["resultado"]
    assert json_js(s) == json_js(e["resultado"])  # también el orden de las claves


def test_g09_g10_no_tocan_el_contexto(esperado):
    h, p, extra = escenario_b()
    py = escenario_py(h, p, dict(extra, usarBusquedaLocal=True))
    ctx = py["ctx"]
    antes = json_js([py["est"], ctx["ocupacion"], ctx["bloquesPorParalelo"], ctx["indice"], ctx["fotografia"]])
    for r in (False, True):
        sugerencias(py["est"], ctx, "CCC3003-01", 1, 5, {"reubicar": r})
    assert json_js([py["est"], ctx["ocupacion"], ctx["bloquesPorParalelo"], ctx["indice"], ctx["fotografia"]]) == antes


# --- runTestsPF ---


@pytest.fixture()
def rt():
    """Lo que runTestsPF arma al empezar (l. 5698-5761)."""
    cfg = config_por_defecto()
    cat = construir_catalogo(pf_fixture(), cfg)
    foto = construir_fotografia(cursos_por_alumno(MATRICULA, cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    rec = construir_recursos(pf_fixture(), cat)
    return {"cfg": cfg, "cat": cat, "foto": foto, "est": est, "rec": rec, "ctx": contexto(cat, foto, cfg, rec)}


def _chocado(rt):
    mov = aplicar_movimiento(rt["est"], rt["ctx"], "ICI2222-01", 1, 0)
    ctx = contexto(rt["cat"], rt["foto"], rt["cfg"], rt["rec"])
    ctx["bloquesPorParalelo"] = mov["bloquesPorParalelo"]
    return mov, ctx


def test_runtests_delta_igual_a_recalculo(rt):  # l. 5761-5768
    mov, _ = _chocado(rt)
    completo = estado_desde_fotografia(rt["foto"], mov["bloquesPorParalelo"], 4)
    assert mov["estado"]["totChoques"] == completo["totChoques"]
    assert json.dumps(mov["estado"]["histVentanaCruda"]) == json.dumps(completo["histVentanaCruda"])
    assert mov["resumen"]["deltaChoques"] > 0


def test_runtests_choques_del_paralelo(rt):  # l. 5771-5776 y 5899-5909
    mov, ctx_chocado = _chocado(rt)
    assert choques_del_paralelo(rt["ctx"], "ICI1111-01")["choques"] == 0
    assert choques_del_paralelo(ctx_chocado, "ICI2222-01")["choques"] > 0
    conf = conflictos_del_paralelo(ctx_chocado, "ICI2222-01", 8)
    assert [[f["con"], f["bloque"], f["alumnos"]] for f in conf["filas"]] == [["ICI1111-01", "Lu 1 - 2", 2]]
    assert conf["total"] == choques_del_paralelo(ctx_chocado, "ICI2222-01")["choques"]
    assert conflictos_del_paralelo(rt["ctx"], "ICI1111-01", 8) == {"filas": [], "total": 0}
    tri = contexto(rt["cat"], [["A-01", "B-01", "C-01"]], rt["cfg"], None)
    tri["bloquesPorParalelo"] = {"A-01": [3], "B-01": [3], "C-01": [3, 4]}
    assert conflictos_del_paralelo(tri, "A-01", 8)["total"] == 2
    assert choques_del_paralelo(tri, "A-01")["choques"] == 2


def test_runtests_lo_imposible_al_final(rt):  # l. 5790-5793
    sug = sugerencias(rt["est"], rt["ctx"], "ICI1111-01", 0, 35)
    assert len(sug[0]["conflictos"]) == 0
    assert len(sug[-1]["conflictos"]) > 0


def test_runtests_externo(rt):  # l. 5800-5807
    fx = pf_fixture()
    fx[2][3] = "MAT1002-XX"
    cat = construir_catalogo(fx, rt["cfg"])
    ctx = contexto(cat, [["MAT1002-XX", "ICI2222-01"]], rt["cfg"], construir_recursos(fx, cat))
    ctx["bloquesPorParalelo"] = bloques_con_movimiento(cat["bloquesPorParalelo"], "ICI2222-01", 1, 0)
    est = estado_desde_fotografia(ctx["fotografia"], ctx["bloquesPorParalelo"], 4)
    assert choques_del_paralelo(ctx, "MAT1002-XX")["choques"] == 1
    assert mejor_destino(est, ctx, "MAT1002-XX") is None


def _ctx_dos(rt):
    fx = pf_fixture()
    fx[6][3:8] = ["ICI1111-1", "CATEDRA", "ANA", "S1", 30]
    cat = construir_catalogo(fx, rt["cfg"])
    return cat, contexto(cat, [["ICI1111-01", "ICI2222-02"]], rt["cfg"], construir_recursos(fx, cat))


def test_runtests_mejor_destino(rt):  # l. 5825-5837
    cat, ctx = _ctx_dos(rt)
    assert cat["bloquesPorParalelo"]["ICI1111-01"] == [0, 7]
    est = estado_desde_fotografia(ctx["fotografia"], ctx["bloquesPorParalelo"], 4)
    assert est["totChoques"] == 1
    mejor = mejor_destino(est, ctx, "ICI1111-01")
    assert mejor["desde"] == "Ma 1 - 2"
    assert mejor["deltaChoques"] == -1
    assert mejor_destino(rt["est"], rt["ctx"], "ICI1111-01") is None


def test_runtests_reubicar(rt):  # l. 5933-5957
    est, ctx = rt["est"], rt["ctx"]
    sin = aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0, {"reubicar": False})
    con = aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0, {"reubicar": True})
    assert sin["resumen"]["deltaChoques"] > 0
    assert con["resumen"]["deltaChoques"] == 0
    assert con["resumen"]["deltaChoquesSinReubicar"] == sin["resumen"]["deltaChoques"]
    assert con["resumen"]["reubicados"] == 2
    assert con["resumen"]["salenDelParalelo"] == 2
    foto_r = [list(x) for x in rt["foto"]]
    for c in con["reubicaciones"]:
        foto_r[c["alumno"]] = c["paralelos"]
    completo = estado_desde_fotografia(foto_r, con["bloquesPorParalelo"], 4)
    assert con["estado"]["totChoques"] == completo["totChoques"]
    assert con["estado"]["totVentana"] == completo["totVentana"]
    assert json.dumps(con["estado"]["histChoques"]) == json.dumps(completo["histChoques"])
    assert json_js(ctx["ocupacion"]) == json_js(ocupacion_desde_fotografia(rt["foto"]))
    sin_alt = aplicar_movimiento(est, ctx, "ICI3333-01", 4, 0, {"reubicar": True})
    assert sin_alt["resumen"]["deltaChoquesSinReubicar"] > 0
    assert sin_alt["resumen"]["reubicados"] == 0
    assert sin_alt["resumen"]["deltaChoques"] == sin_alt["resumen"]["deltaChoquesSinReubicar"]
    mejor_r = sugerencias(est, ctx, "ICI2222-01", 1, 35, {"reubicar": True})
    assert all(s["deltaChoques"] <= max(0, s["deltaChoquesSinReubicar"]) for s in mejor_r)


def test_runtests_alumnos_con_choque_y_orden(rt):  # l. 5996-6015 y 6057-6063
    est, ctx = rt["est"], rt["ctx"]
    mov_a = aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0, {"reubicar": False})
    rec = estado_desde_fotografia(rt["foto"], mov_a["bloquesPorParalelo"], 4)
    antes = est["conCarga"] - (est["histChoques"].get("0") or 0)
    despues = rec["conCarga"] - (rec["histChoques"].get("0") or 0)
    assert mov_a["resumen"]["deltaAlumnosConChoque"] == despues - antes == 2
    mov_b = aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0, {"reubicar": True})
    assert mov_b["resumen"]["deltaAlumnosConChoque"] == 0
    assert mov_b["resumen"]["deltaAlumnosConChoqueSinReubicar"] == 2
    pocos = {"conflictos": [], "deltaAlumnosConChoque": 1, "deltaChoques": 4, "deltaVentanaCruda": 0}
    muchos = {"conflictos": [], "deltaAlumnosConChoque": 3, "deltaChoques": 3, "deltaVentanaCruda": 0}
    assert ordenar_sugerencias([muchos, pocos])[0] is pocos
    legal = {"conflictos": [], "deltaAlumnosConChoque": 2, "deltaChoques": 2, "deltaVentanaCruda": 0}
    ilegal = {"conflictos": ["x"], "deltaAlumnosConChoque": -9, "deltaChoques": -9, "deltaVentanaCruda": 0}
    assert ordenar_sugerencias([ilegal, legal])[0] is legal
    assert sugerencia_mejora({"deltaAlumnosConChoque": -1, "deltaChoques": 3}) is True
    assert sugerencia_mejora({"deltaAlumnosConChoque": 0, "deltaChoques": -1}) is True
    assert sugerencia_mejora({"deltaAlumnosConChoque": 1, "deltaChoques": -5}) is False
    ord_ = [
        {"conflictos": [], "deltaAlumnosConChoque": 0, "deltaVentanaCruda": 5, "deltaChoques": 0, "hacia": "b"},
        {"conflictos": [], "deltaAlumnosConChoque": 0, "deltaVentanaCruda": -3, "deltaChoques": 9, "hacia": "a"},
        {"conflictos": [], "deltaAlumnosConChoque": 2, "deltaVentanaCruda": -50, "deltaChoques": 2, "hacia": "c"},
        {"conflictos": ["x"], "deltaAlumnosConChoque": -5, "deltaVentanaCruda": 0, "deltaChoques": -5, "hacia": "d"},
    ]
    assert [s["hacia"] for s in ordenar_sugerencias(ord_)] == ["a", "b", "c", "d"]
    assert comparar_sugerencias(ord_[0], ord_[1]) == 8


def test_runtests_cifras_tras_mover_y_preparacion_intacta(rt):  # l. 6034-6046
    ctx = rt["ctx"]
    prep = preparar_movimiento(ctx, "ICI2222-01", 1)
    copia = json_js(prep)
    dif = 0
    for hz in range(35):
        nuevos = bloques_con_movimiento(ctx["bloquesPorParalelo"], "ICI2222-01", 1, hz)
        for k, al in enumerate(ctx["indice"]["ICI2222-01"]):
            lento = metricas_alumno(ctx["fotografia"][al], nuevos, 4)
            r = metricas_tras_mover(prep["alumnos"][k], prep, hz)  # runTestsPF reordena las claves así
            if json_js(lento) != json_js({"ventana": r["ventana"], "ventanaCruda": r["ventanaCruda"],
                                          "choques": r["choques"]}):
                dif += 1
    assert dif == 0
    assert json_js(preparar_movimiento(ctx, "ICI2222-01", 1)) == json_js(prep) == copia


def test_runtests_choques_por_bloque(rt):  # l. 6066-6079
    _, ctx = _ctx_dos(rt)
    pb = choques_por_bloque(ctx, "ICI1111-01")
    assert [pb[0], pb[7]] == [{"choques": 0, "alumnos": 0}, {"choques": 1, "alumnos": 1}]
    assert pb[0]["choques"] + pb[7]["choques"] == choques_del_paralelo(ctx, "ICI1111-01")["choques"]
    assert conflictos_del_bloque(ctx, "ICI1111-01", 0, 8)["filas"] == []
    assert [[f["con"], f["alumnos"], len(f["tambienEn"])] for f in conflictos_del_bloque(ctx, "ICI1111-01", 7, 8)["filas"]] \
        == [["ICI2222-02", 1, 0]]
    dos = contexto(rt["cat"], [["A-01", "B-01"]], rt["cfg"], None)
    dos["bloquesPorParalelo"] = {"A-01": [3, 10], "B-01": [3, 10]}
    t = conflictos_del_bloque(dos, "A-01", 3, 8)["filas"][0]
    assert [t["con"], [x["bloque"] for x in t["tambienEn"]]] == ["B-01", ["Ma 7 - 8"]]


def test_runtests_vista_previa(rt):  # l. 6245-6258 (pfResumenTrasMovimiento_)
    ctx = contexto(rt["cat"], rt["foto"], rt["cfg"], rt["rec"])
    ctx.update(estado=rt["est"], replicas=1, busquedaLocal=True)
    tras_sin = resumen_tras_movimiento(ctx, "ICI2222-01", 1, 0, False)
    tras_con = resumen_tras_movimiento(ctx, "ICI2222-01", 1, 0, True)
    # pfResumenDeContexto_ sin caché (Sesión 13): armar_resumen con la ocupación completa.
    antes = armar_resumen(rt["cat"], ocupacion_completa(rt["cat"], rt["foto"]), rt["est"], 1, True, 8, rt["foto"])
    assert [antes["alumnosConChoque"], tras_sin["resumen"]["alumnosConChoque"]] == [0, 2]
    assert [tras_con["resumen"]["alumnosConChoque"], tras_con["reubicados"]] == [0, 2]
    assert tras_con["resumen"]["desbalance"] != antes["desbalance"]
    assert "ICI1111-01|ICI2222-01" in [p["a"] + "|" + p["b"] for p in tras_sin["resumen"]["choquesTop"]]
    assert [json.dumps(ctx["bloquesPorParalelo"]["ICI2222-01"]), ctx["estado"]["totChoques"]] \
        == ["[1]", rt["est"]["totChoques"]]


def test_runtests_clave_protegida(rt):  # l. 6263-6273
    sug = sugerencias(rt["est"], rt["ctx"], "ICI1111-01", 0, 35, {})
    en = next(s for s in sug if s["idHasta"] == 24)
    assert "Ju 7 - 8 es clave protegida de la Escuela" in en["conflictos"]
    assert sug.index(en) >= next(i for i, s in enumerate(sug) if s["conflictos"])
    cfg = config_por_defecto()
    cfg["bloquesProtegidos"] = []
    ctx = contexto(rt["cat"], rt["foto"], cfg, rt["rec"])
    en = next(s for s in sugerencias(rt["est"], ctx, "ICI1111-01", 0, 35, {}) if s["idHasta"] == 24)
    assert "Ju 7 - 8 es clave protegida de la Escuela" not in en["conflictos"]


def test_runtests_bloques_del_paralelo(rt):  # l. 6276-6286
    fx = pf_fixture()
    fx[6][3], fx[6][4], fx[6][6] = "ICI1111-1", "AYUDANTIA", "S1"
    fx[7][3], fx[7][4], fx[7][6] = "ICI1111-1", "LABORATORIO", "S1"
    fx[7][8], fx[7][9], fx[7][11] = "ICI1111-1", "LABORATORIO", "S2"
    cat = construir_catalogo(fx, rt["cfg"])
    ctx = contexto(cat, [["ICI1111-01", "ICI2222-02"]], rt["cfg"], None)
    bl = bloques_del_paralelo(ctx, "ICI1111-01", 7, choques_por_bloque(ctx, "ICI1111-01"))
    assert [[b["bloque"], "/".join(b["actividades"]), ",".join(b["salas"]), b["alumnosConChoque"], b["actual"]]
            for b in bl] == [["Lu 1 - 2", "Cátedra", "S1", 0, False], ["Ma 1 - 2", "Ayudantía", "S1", 1, True],
                             ["Mi 1 - 2", "Laboratorio", "S1,S2", 0, False]]


def test_runtests_cambios_desde_foto():  # l. 6312-6317
    assert cambios_desde_foto(None, {"A-01": [1]}) is None
    assert cambios_desde_foto({"A-01": [1, 8], "B-01": [3]}, {"A-01": [8, 1], "B-01": [24], "C-01": [2]}) == [
        {"paralelo": "B-01", "antes": ["Lu 7 - 8"], "ahora": ["Ju 7 - 8"]},
        {"paralelo": "C-01", "antes": [], "ahora": ["Lu 5 - 6"]}]
    assert cambios_desde_foto({"A-01": [4, 5, 13]}, {"A-01": [2, 5, 13]}) == [
        {"paralelo": "A-01", "antes": ["Lu 9 - 10"], "ahora": ["Lu 5 - 6"]}]
