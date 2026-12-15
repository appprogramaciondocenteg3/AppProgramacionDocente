"""Otras ediciones (Sesión 11b) sin Node: inmutabilidad, casos límite y decisiones [PROP].

La paridad está en ``test_ediciones_vivo.py``. Datos inventados.
"""

from __future__ import annotations

import copy
import json

import pytest

from apoyo_diagnosticos import grilla_diagnosticos
from motor.cambios import (alternar_a3, aplicar_cambio_sala, cambiar_sala, cambiar_tipo, contexto_de_trabajo,
                           deshacer, eliminar_clase, eliminar_fuera, eliminar_varios, intercambiar_salas,
                           invertir_profesores, salas_mismo_bloque, se_puede_invertir, trabajo_inicial)
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.diagnosticos import fuera_de_planilla
from test_cambios_vivo import _grilla


def _preparar(semilla: int = 3):
    h, p = _grilla(semilla)
    cfg = config_por_defecto()
    cfg.update({"semilla": semilla, "ventanaIdeal": 4, "salasReplica": {"S4": "S3"}})
    return h, p, cfg, trabajo_inicial(h, p, cfg, 2, True)


def _clase(t, cfg, cond=lambda e: True):
    return next(e for e in construir_catalogo(t["grilla"], cfg)["entradas"] if not e["replica"] and cond(e))


def _todas(t, cfg, p, e):
    sala = salas_mismo_bloque(t["grilla"], e, cfg)
    op = {"id": e["bloque"], "a": {"e": e, "de": e["columna"]}, "b": {"e": e, "de": 3 if e["columna"] != 3 else 8}}
    return [
        lambda: cambiar_tipo(t, cfg, e, e["paralelo"], "TALLER"),
        lambda: alternar_a3(t, e, e["paralelo"], {}),
        lambda: eliminar_clase(t, cfg, p, e, e["paralelo"]),
        lambda: eliminar_fuera(t, cfg, ["ZZZ0000-1"]),
        lambda: intercambiar_salas(t, op, {}),
        lambda: cambiar_sala(t, cfg, e, e["paralelo"], sala[0], {}) if sala else t,
        lambda: invertir_profesores(t, cfg, e["paralelo"]),
    ]


def test_no_mutan_lo_que_reciben_y_deshacer_vuelve():
    h, p, cfg, t = _preparar()
    e = _clase(t, cfg)
    antes = json.dumps(t, sort_keys=True, default=str)
    copia = copy.deepcopy(t)
    for f in _todas(t, cfg, p, e):
        nuevo = f()
        assert json.dumps(t, sort_keys=True, default=str) == antes
        if nuevo["pila"] != t["pila"]:
            d = deshacer(nuevo)
            for k in ("grilla", "fotografia", "estado", "bloquesFoto", "pendientes", "pila"):
                assert d[k] == copia[k], k


def test_tipo_invalido_lanza_antes_de_escribir():
    h, p, cfg, t = _preparar()
    e = _clase(t, cfg)
    for tipo in ("SEMINARIO", "catedra", "constructor", None):
        with pytest.raises(ValueError):
            cambiar_tipo(t, cfg, e, e["paralelo"], tipo)


def test_eliminar_varios_sin_marcados_o_con_claves_que_no_estan():
    h, p, cfg, t = _preparar()
    assert eliminar_varios(t, {}, []) == t
    assert eliminar_varios(t, {"X-1": {"celdas": []}}, ["Y-1"]) == t
    with pytest.raises(NotImplementedError):
        eliminar_varios(t, {}, ["constructor"])


def test_eliminar_varios_con_los_grupos_de_otro_modo():
    """La RC4 pasa los grupos de su modo: ``eliminar_varios`` no los vuelve a calcular."""
    h, p, extra = grilla_diagnosticos(2)
    cfg = config_por_defecto()
    cfg.update(extra)
    t = trabajo_inicial(h, p, cfg, 1, False)
    grupos = fuera_de_planilla(construir_catalogo(h, cfg), h)
    k = next(iter(grupos))
    solo = {k: grupos[k]}
    a, b = eliminar_varios(t, solo, list(grupos)), eliminar_fuera(t, cfg, [k])
    assert a["grilla"] == b["grilla"] and a["pendientes"] == b["pendientes"]
    assert a["fotografia"] is t["fotografia"]  # no cambia la fotografía


def test_invertir_sin_dos_nombres_no_cambia_nada():
    h, p, cfg, t = _preparar()
    for f in h[2:]:
        for c in range(3, len(f) - 5, 5):
            if f[c]:
                f[c + 2] = "ANA"
    t = trabajo_inicial(h, p, cfg, 1, False)
    e = _clase(t, cfg)
    assert invertir_profesores(t, cfg, e["paralelo"]) == t
    assert invertir_profesores(t, cfg, "ZZZ9999-01") == t
    assert not se_puede_invertir(contexto_de_trabajo(t, cfg)["recursos"], e["paralelo"])
    assert not se_puede_invertir(None, e["paralelo"])


def test_invertir_tres_profesores_y_ayudantia():
    h, p, cfg, t = _preparar()
    e = _clase(t, cfg, lambda x: x["actividad"] != "AYUDANTIA")
    h2 = copy.deepcopy(t["grilla"])
    h2[e["fila"]][e["columna"] + 2] = " ANA ,BETO,, CARL"
    t2 = dict(t, grilla=h2)
    r = invertir_profesores(t2, cfg, e["paralelo"])
    assert r["grilla"][e["fila"]][e["columna"] + 2] == "BETO, ANA, CARL"
    cambio = r["pendientes"][-1]
    assert list(cambio) == ["tipo", "paralelo", "texto", "verificado", "descripcion"]
    assert cambio["descripcion"].endswith("(cátedra BETO, taller ANA)")


def test_cambio_de_sala_no_cambia_la_fotografia():
    h, p, cfg, t = _preparar()
    e = next(x for x in construir_catalogo(t["grilla"], cfg)["entradas"]
             if not x["replica"] and salas_mismo_bloque(t["grilla"], x, cfg))
    s = salas_mismo_bloque(t["grilla"], e, cfg)[0]
    r = aplicar_cambio_sala(t, cfg, e, e["paralelo"], s["columna"] - 1, {})
    assert r["fotografia"] is t["fotografia"] and r["estado"] is t["estado"]
    c = r["pendientes"][-1]
    assert (c["reubicar"], c["reubicados"], c["verificado"], c["destino"]) == (False, 0, 0, e["bloque"])
    assert "tipo" not in c
