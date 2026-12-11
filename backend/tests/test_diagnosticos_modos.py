"""Modos nuevos de la Sesión 12 [CONF Ignacio 2026-12-10]: ``"v07"`` (conflictos de profesores
con su tipo) y ``"v21"`` (reservas como bloqueo de sala). El modo ``"antiguo"`` (por
defecto) tiene paridad en ``test_diagnosticos_vivo.py``; aquí se prueba que el nuevo da lo
mismo más lo que agrega, sin cambiar el orden.
"""

from __future__ import annotations

import pytest

from apoyo_diagnosticos import escenario_diag_py, grilla_diagnosticos
from motor.cambios import salas_libres
from motor.diagnosticos import (BLOQUEOS_DE_SALA, bloqueos_de_sala, conflictos_de_profesores, conflictos_profesor_asig,
                                fuera_de_planilla, info_salas, tipo_fuera)

SEMILLAS = [1, 2, 3, 4, 5, 6]


def _sin_v07(x):
    return {k: v for k, v in x.items() if k not in ("codigo", "tipo", "bloqueado")}


@pytest.mark.parametrize("semilla", SEMILLAS)
def test_v07_conflictos_de_profesores(semilla):
    h, pred, extra = grilla_diagnosticos(semilla)
    e = escenario_diag_py(h, pred, extra)
    antiguo = conflictos_de_profesores(e["cat"], e["rec"])
    v07 = conflictos_de_profesores(e["cat"], e["rec"], "v07")
    assert len(v07) == len(antiguo)
    for a, n in zip(antiguo, v07):
        assert [a["nombre"], a["dobles"], a["noDisp"]] == \
            [n["nombre"], [_sin_v07(b) for b in n["dobles"]], [_sin_v07(b) for b in n["noDisp"]]]
        assert all(b["codigo"] == "ocupado" and b["tipo"] == "duro" for b in n["dobles"])
        assert all(b["codigo"] == "no_disponible" and b["tipo"] == "blando" for b in n["noDisp"])
        assert n["bloqueado"] is bool(n["dobles"])
        assert "bloqueado" not in a and all("tipo" not in b for b in a["dobles"] + a["noDisp"])
    assert any(x["bloqueado"] for x in v07) and any(x["noDisp"] for x in v07)


@pytest.mark.parametrize("semilla", SEMILLAS)
def test_v07_conflictos_profesor_asig(semilla):
    h, pred, extra = grilla_diagnosticos(semilla)
    e = escenario_diag_py(h, pred, extra)
    vistos = set()
    for p in e["cat"]["paralelos"][:8]:
        for t in ("CATEDRA", "TALLER"):
            for i in range(35):
                a = conflictos_profesor_asig(i, p, t, e["cat"], e["rec"], e["cfg"])
                n = conflictos_profesor_asig(i, p, t, e["cat"], e["rec"], e["cfg"], modo="v07")
                assert [x["texto"] for x in n] == a
                for x in n:
                    assert (x["codigo"], x["tipo"]) in {("ocupado", "duro"), ("no_disponible", "blando")}
                    assert x["texto"].startswith(x["profesor"] + " ")
                    vistos.add(x["codigo"])
                    if x["codigo"] == "ocupado":
                        assert x["texto"].endswith("(" + x["paralelos"][0] + ")")
    assert vistos == {"ocupado", "no_disponible"}


@pytest.mark.parametrize("semilla", SEMILLAS)
def test_v21_reservas_como_bloqueo(semilla):
    h, pred, extra = grilla_diagnosticos(semilla)
    e = escenario_diag_py(h, pred, extra)
    cat, cfg = e["cat"], e["cfg"]
    antiguo = fuera_de_planilla(cat, h)
    v21 = fuera_de_planilla(cat, h, "v21")
    bloqueos = bloqueos_de_sala(cat, h, info_salas(h, cat))
    reservas = {t: g for t, g in antiguo.items() if tipo_fuera(g, cfg, "v21") == BLOQUEOS_DE_SALA}
    assert reservas, "la grilla debe traer reservas"
    # lo demás, igual y en el mismo orden
    assert v21 == {t: g for t, g in antiguo.items() if t not in reservas}
    assert all(tipo_fuera(g, cfg, "v21") == tipo_fuera(g, cfg) for g in v21.values())
    # «RESERVADO …» y «reservado …» (sin distinguir mayúsculas); «PEDIDA» sigue como antes
    assert all(t.upper().startswith("RESERV") for t in reservas)
    assert all(tipo_fuera(g, cfg) == "Reservas y textos sueltos" for g in reservas.values())
    assert any("PEDIDA" in t and tipo_fuera(g, cfg, "v21") == "Reservas y textos sueltos" for t, g in v21.items())
    # cada celda de las reservas es un bloqueo, en el orden de las excluidas
    assert sorted((b["fila"], b["columna"]) for b in bloqueos) == \
        sorted((c["fila"], c["columna"]) for g in reservas.values() for c in g["celdas"])
    si = info_salas(h, cat)
    for b in bloqueos:
        assert b["sala"] == si[b["columna"]]["nombre"] and b["texto"] == str(h[b["fila"]][b["columna"]])
        # la sala reservada no aparece libre en su bloque [OBS]
        assert b["columna"] + 1 not in [s["columna"] for s in salas_libres(h, b["fila"], None, None, cfg)]


def test_modo_desconocido():
    h, pred, extra = grilla_diagnosticos(1)
    e = escenario_diag_py(h, pred, extra)
    with pytest.raises(ValueError):
        fuera_de_planilla(e["cat"], h, "v22")
    with pytest.raises(ValueError):
        conflictos_de_profesores(e["cat"], e["rec"], "V07")
