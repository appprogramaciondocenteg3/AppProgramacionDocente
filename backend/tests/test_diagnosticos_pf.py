"""Diagnósticos (Sesión 12): G-12 (``combinaciones``) y los asertos de runTestsPF.

runTestsPF: PF_Todo.gs l. 5779-5787 (severidad), 5849-5850 (``pfAjustarMatriz_``, «no
migrar»: no se porta), 6287-6383 (reparto, frases y combinaciones), 6403-6427 (horas) y
6446-6470 (ResumenHorarios, en ``test_exportar.py``). Todo sale del motor de Python.
"""

from __future__ import annotations

from apoyo import json_js, pf_fixture
from apoyo_movimientos import escenario_b
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.diagnosticos import (COLORES_SEVERIDAD, combinaciones, compara_horas, diagnostico_reparto,
                                horas_de_mallas, horas_del_paralelo, por_que_reparto, revisar_horas, severidad,
                                texto_horas)
from motor.movimientos import contexto


def _catalogo():
    return construir_catalogo(pf_fixture(), config_por_defecto())


# --- G-12 (combinaciones; salasLibres está en test_cambios.py) ---


def test_g12_combinaciones(esperado):
    h, _, extra = escenario_b()
    cfg = config_por_defecto()
    cfg.update(extra)
    cat = construir_catalogo(h, cfg)
    e = esperado("G-12")
    r = [combinaciones(cat, a) for a in e["entradas"]["combinaciones"]]
    assert r == e["resultado"]["combinaciones"]
    assert json_js(r) == json_js(e["resultado"]["combinaciones"])


# --- severidad (l. 5779-5787) ---


def test_runtests_severidad():
    color = lambda a, i: COLORES_SEVERIDAD.get(severidad(a, i))  # noqa: E731
    assert severidad(0, 40) is None
    assert color(20, 40) == "#f4a9a9"
    assert color(10, 40) == "#f8d7a3"
    assert color(1, 40) == "#fbf1c7"
    assert color(1043, 6402) == "#fbf1c7"
    assert color(47, 48) == "#f4a9a9"


# --- reparto (l. 6287-6309) ---


def _ctx(foto, cat=None):
    return contexto(cat or _catalogo(), foto, config_por_defecto(), None)


def test_runtests_reparto():
    cat = _catalogo()
    ctx = _ctx([["ICI2222-01", "X-01"], ["ICI2222-01", "X-01"], ["ICI2222-01", "X-01"], ["ICI2222-02"]], cat)
    ctx["bloquesPorParalelo"] = dict(cat["bloquesPorParalelo"])
    ctx["bloquesPorParalelo"]["X-01"] = [7]
    rp = por_que_reparto(ctx, "ICI2222")
    assert [[f["paralelo"], f["alumnos"], f["chocarian"]] for f in rp["filas"]] == [["ICI2222-01", 3, 0],
                                                                                   ["ICI2222-02", 1, 3]]
    assert [[c["con"], c["bloques"], c["alumnos"]] for c in rp["filas"][1]["causas"]] == [["X-01", ["Ma 1 - 2"], 3]]
    assert [f["leConviene"] for f in rp["filas"]] == [3.5, 0.5]
    assert [rp["total"], rp["explicaChoques"]] == [4, True]
    assert por_que_reparto(ctx, "ICI1111") is None

    ctx4 = _ctx([["ICI2222-01", "Y-01"], ["ICI2222-02"]], cat)
    ctx4["bloquesPorParalelo"] = {"ICI2222-01": [1, 8], "ICI2222-02": [7], "Y-01": [1, 8]}
    ctx4["catalogo"] = {"cursoParalelos": {"ICI2222": ["ICI2222-01", "ICI2222-02"]}}
    c4 = por_que_reparto(ctx4, "ICI2222")["filas"][0]["causas"][0]
    assert [c4["con"], c4["alumnos"], c4["bloques"]] == ["Y-01", 1, ["Lu 3 - 4", "Ma 3 - 4"]]

    ctx3 = _ctx([["ICI2222-01"], ["ICI2222-02"], ["ICI2222-01"]], cat)
    assert por_que_reparto(ctx3, "ICI2222")["explicaChoques"] is False


def test_runtests_reparto_cambios_desde_foto():
    cat = _catalogo()
    ctx = _ctx([["ICI2222-01", "ICI1111-01"], ["ICI2222-02"]], cat)
    ctx["bloquesFoto"] = dict(cat["bloquesPorParalelo"])
    ctx["bloquesFoto"]["ICI1111-01"] = [5]
    ctx["bloquesFoto"]["ICI4444-01"] = [6]
    assert [c["paralelo"] for c in por_que_reparto(ctx, "ICI2222")["cambiosDesdeFoto"]] == ["ICI1111-01"]


# --- la frase que explica el reparto (l. 6342-6368) ---


def test_runtests_frases():
    rep = {"curso": "X", "total": 100, "cambiosDesdeFoto": [], "filas": [
        {"paralelo": "X-01", "numero": "1", "alumnos": 80, "chocarian": 10, "leConviene": 70, "ventanas": 3,
         "causas": []},
        {"paralelo": "X-02", "numero": "2", "alumnos": 20, "chocarian": 60, "leConviene": 30, "ventanas": 3,
         "causas": [{"con": "Y-01", "bloques": ["Lu 1 - 2"], "alumnos": 60}]}]}
    assert diagnostico_reparto(rep, "X-02", 1, False) == (
        "-2 tiene pocos alumnos (20; el promedio de la asignatura es 50). Es por choques: le chocaría al 60% de los "
        "alumnos de X, sobre todo con Y-01 (Lu 1 - 2); a -1, el más lleno, solo al 10%.")
    rep["filas"][1]["chocarian"] = 12
    rep["filas"][1]["ventanas"] = 5
    t = diagnostico_reparto(rep, "X-02", 1, True)
    assert "No es por choques: le chocaría al 12%" in t and "aquí tendrían 5 en promedio; en -1, 3" in t
    rep["filas"][1]["ventanas"] = 3
    assert "Tampoco lo explican las ventanas" in diagnostico_reparto(rep, "X-02", 1, True)
    rep["filas"][0]["chocarian"] = 12
    assert "No es por choques" in diagnostico_reparto(rep, "X-02", 1, True)
    assert "Regénerala" in diagnostico_reparto(rep, "X-02", 1, False)
    assert diagnostico_reparto(rep, "X-01", 1, True).startswith("-1 tiene más alumnos que el promedio (80 contra 50)")
    rep["filas"][0]["alumnos"] = 50
    rep["filas"][1]["alumnos"] = 50
    assert diagnostico_reparto(rep, "X-01", 1, False) == "-1 tiene un reparto parejo con los demás paralelos de X."


# --- ¿se pueden tomar juntas? (l. 6371-6383) ---


def test_runtests_combinaciones():
    cat = {"cursoParalelos": {"A": ["A-01", "A-02"], "B": ["B-01", "B-02"], "C": ["C-01"]},
           "bloquesPorParalelo": {"A-01": [0, 7], "A-02": [1, 8], "B-01": [0], "B-02": [2], "C-01": [8]}}
    comb = combinaciones(cat, ["A", "B", "C"])
    assert [comb["total"], comb["sinChoque"], sorted(comb["mejores"][0]["paralelos"])] == [4, 1, ["A-01", "B-02", "C-01"]]
    cat["bloquesPorParalelo"]["B-02"] = [7]
    comb2 = combinaciones(cat, ["A", "B", "C"])
    assert [comb2["sinChoque"], comb2["minChoques"], sorted(comb2["sinEstaSePuede"]), comb2["siempreChocan"]] == \
        [0, 1, ["A", "B", "C"], []]
    cat["bloquesPorParalelo"]["A-02"] = [0]
    cat["bloquesPorParalelo"]["B-02"] = [0]
    assert combinaciones(cat, ["A", "B"])["siempreChocan"] == [{"a": "A", "b": "B"}]
    assert combinaciones(cat, ["A"])["mejores"] == []


# --- horas según MALLAS (l. 6403-6427) ---


def test_runtests_horas():
    mallas = [["Clave", "Nombre", "CÁTEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"],
              ["ICI1111", "x", 4, 2, 0, 0], ["ICI2222", "y", 2, 0, 0, 0], ["ICI1111", "x", 9, 9, 9, 9],
              ["ICI3333", "z", 0, 1, 1, 0]]
    hm = horas_de_mallas(mallas)
    assert [hm["ICI1111"], hm["ICI3333"]["TALLER"]] == [{"CATEDRA": 4, "AYUDANTIA": 2, "TALLER": 0, "LABORATORIO": 0}, 1]
    cat = _catalogo()
    assert horas_del_paralelo(cat, "ICI1111-01") == {"CATEDRA": 2}
    rh = revisar_horas(cat, hm, ["ICI1111-01", "ICI2222-01", "ICI2222-02", "ICI2222-07"])
    assert [[x["faltan"], x["sobran"], texto_horas(x)] for x in rh if x["paralelo"] == "ICI1111-01"] == \
        [[4, 0, "cátedra 2/4 · ayudantía 0/2"]]
    assert [[x["sinHorario"], x["faltan"]] for x in rh if x["paralelo"] == "ICI2222-07"] == [[True, 2]]
    assert len([x for x in rh if x["paralelo"] == "ICI2222-01"]) == 0
    assert [compara_horas({"TALLER": 2}, {"AYUDANTIA": 1, "TALLER": 1})["impar"],
            compara_horas({"TALLER": 4}, {"AYUDANTIA": 1, "TALLER": 1})["impar"]] == [True, False]
    c = compara_horas({"CATEDRA": 6, "OTRA": 2}, {"CATEDRA": 4})
    assert [c["sobran"], c["otras"]] == [4, ["OTRA"]]


def test_revisar_horas_impares_al_final(legacy_js):
    """Un reparto impar (mismo total, otro tipo) va al final aunque su desajuste sea mayor."""
    hm = {"ICI1111": {"TALLER": 1, "AYUDANTIA": 1}, "ICI3333": {"CATEDRA": 4}}
    rh = revisar_horas(_catalogo(), hm)
    assert [[x["paralelo"], x["impar"], x["faltan"] + x["sobran"]] for x in rh] == \
        [["ICI3333-01", False, 2], ["ICI1111-01", True, 4]]
    assert json_js(rh) == json_js(legacy_js(
        f"m.pfRevisarHoras_(m.pfConstruirCatalogo_(m.pfFixture_(), m.pfConfigPorDefecto()), {json_js(hm)})"))
