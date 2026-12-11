"""Parte B (Sesión 10): conflictos con tipo y sugerencias con ``bloqueado``/``motivo``.

Solo lo confirmado por Ignacio (V-07, 2026-12-10): «ya hace clases ahí» es duro; «no está
disponible» es blando; la clave protegida sigue como aviso (blando). El modo antiguo
(``sugerencias``) no cambia: G-09/G-10 siguen en ``test_movimientos.py``.
"""

from __future__ import annotations

import pytest

from apoyo import json_js, pf_fixture
from apoyo_movimientos import escenario_b, escenario_py, grilla_inventada
from motor.catalogo import construir_catalogo, ids_bloques
from motor.config import config_por_defecto
from motor.movimientos import conflictos_detallados, sugerencias, sugerencias_detalladas
from motor.recursos import conflictos, construir_recursos

_EXTRA_CLAVES = ["conflictosDetallados", "bloqueado", "motivo"]


def test_fixture_tipos_de_conflicto():
    cat = construir_catalogo(pf_fixture(), config_por_defecto())
    rec = construir_recursos(pf_fixture(), cat)
    ocupado = conflictos_detallados(rec, "ICI4444-01", 34, 0)
    assert ocupado == [{"codigo": "ocupado", "tipo": "duro", "texto": "ANA ya hace clases ahí (ICI1111-01)",
                        "profesor": "ANA", "paralelos": ["ICI1111-01"]}]
    no_disp = conflictos_detallados(rec, "ICI1111-01", 0, 4)
    assert [d["codigo"] for d in no_disp] == ["no_disponible"] and no_disp[0]["tipo"] == "blando"
    prot = conflictos_detallados(rec, "ICI1111-01", 0, 24, protegidos=ids_bloques(["Ju 7 - 8"]))
    assert prot[-1] == {"codigo": "clave_protegida", "tipo": "blando", "texto": "Ju 7 - 8 es clave protegida de la Escuela"}
    assert conflictos_detallados(None, "ICI1111-01", 0, 4) == []


def _revisar(est, ctx, paralelo, desde, opciones):
    antiguo = sugerencias(est, ctx, paralelo, desde, 35, opciones)
    nuevo = sugerencias_detalladas(est, ctx, paralelo, desde, 35, opciones)
    assert len(nuevo) == len(antiguo)
    for a, n in zip(antiguo, nuevo, strict=True):
        assert list(n) == list(a) + _EXTRA_CLAVES  # mismas claves, mismo orden, tres más al final
        assert json_js({k: n[k] for k in a}) == json_js(a)
        textos = [d["texto"] for d in n["conflictosDetallados"]]
        assert textos == a["conflictos"]
        duros = [t for t in textos if " ya hace clases ahí (" in t]
        assert n["bloqueado"] is bool(duros)
        assert n["motivo"] == (duros[0] if duros else None)
        rec = ctx["recursos"]
        if rec:
            sin_prot = conflictos(rec, paralelo, desde, a["idHasta"], (opciones or {}).get("profesorSupuesto"))
            assert textos[:len(sin_prot)] == sin_prot
    return nuevo


def test_escenario_b_mismo_orden_y_textos():
    h, p, extra = escenario_b()
    py = escenario_py(h, p, dict(extra, usarBusquedaLocal=True))
    nuevo = _revisar(py["est"], py["ctx"], "CCC3003-01", 1, {"reubicar": True})
    assert any(s["conflictosDetallados"] for s in nuevo)


@pytest.mark.parametrize("semilla", range(6))
def test_grillas_inventadas(semilla):
    h, p = grilla_inventada(semilla + 50, alumnos=30)
    py = escenario_py(h, p, {"semilla": semilla, "ventanaIdeal": 4, "usarBusquedaLocal": True,
                             "bloquesProtegidos": ["Ju 7 - 8", "Lu 1 - 2"]})
    hay_duro = False
    for q, bl in py["ctx"]["bloquesPorParalelo"].items():
        for supuesto in (None, "ANA"):
            for s in _revisar(py["est"], py["ctx"], q, bl[0], {"profesorSupuesto": supuesto}):
                hay_duro |= s["bloqueado"]
    assert hay_duro, "las grillas deben ejercitar algún conflicto duro"
