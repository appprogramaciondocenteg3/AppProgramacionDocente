"""Revisión de la Sesión 11b: casos que las pruebas de la sesión no cubrían, contra ``PF_App.html``.

- H1: ``"__proto__"`` entre los marcados de «fuera de la planilla»: ``Object.keys(marcadosFuera)``
  nunca la da (asignarla no crea una clave propia), así que JS la ignora; el motor lanzaba
  ``NotImplementedError``.
- H2 (huecos de las mutaciones de la revisión): el nombre de la sala cuando ``salasInfo`` no
  tiene la columna (respaldo ``entrada.sala`` en el cambio de sala, ``''`` en intercambiar y
  en quitar A3), y los espacios de ``trim`` de JS al invertir profesores (``\\ufeff`` sí,
  ``\\x1c`` no; ``str.strip`` de Python hace lo contrario).

Datos inventados (``grilla_inventada``, ``grilla_diagnosticos``).
"""

from __future__ import annotations

from typing import Any

from apoyo import a_js, json_js
from apoyo_diagnosticos import grilla_diagnosticos
from motor.cambios import (alternar_a3, aplicar_cambio_sala, eliminar_fuera, eliminar_varios, intercambiar_salas,
                           invertir_profesores, salas_libres, trabajo_inicial)
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.diagnosticos import fuera_de_planilla
from test_cambios_vivo import _grilla

FOTO_JS = ("JSON.parse(JSON.stringify([grilla, ctx.fotografia, ctx.estado, ctx.bloquesFoto, pendientes, "
           "pilaDeshacer]))")


def _preparar_js(cfg: dict[str, Any], replicas: object, busqueda_local: bool) -> str:
    return (f"cfg = m.pfConfigPorDefecto(); Object.assign(cfg, {a_js(cfg)}); grilla = H.map(function (f) "
            "{ return f.slice(); }); catalogo = m.pfConstruirCatalogo_(grilla, cfg); "
            "recursos = m.pfRecursos_(grilla, catalogo, cfg.horasMallas); armarSalas(); "
            f"__PREDICCION = P; generarFotografia({a_js(replicas)}, {a_js(busqueda_local)}, false, ''); ")


def _foto(t: dict[str, Any]) -> list[Any]:
    return [t["grilla"], t["fotografia"], t["estado"], t["bloquesFoto"], t["pendientes"], t["pila"]]


def _config(semilla: int) -> dict[str, Any]:
    cfg = config_por_defecto()
    cfg.update({"semilla": semilla, "ventanaIdeal": 4, "salasReplica": {"S4": "S3"}})
    return cfg


def test_proto_entre_los_marcados_se_ignora(legacy_ediciones):
    """H1: ``marcadosFuera["__proto__"] = true`` no crea una clave: JS borra solo los demás."""
    h, p, extra = grilla_diagnosticos(5)
    cfg = config_por_defecto()
    cfg.update(extra)
    t = trabajo_inicial(h, p, cfg, 1, False)
    claves = list(fuera_de_planilla(construir_catalogo(h, cfg), h))
    marcados = ["__proto__", claves[0], "__proto__"]
    py = _foto(eliminar_fuera(t, cfg, marcados))
    js = legacy_ediciones(_preparar_js(cfg, 1, False) + "marcadosFuera = {}; "
                          "M.forEach(function (k) { marcadosFuera[k] = true; }); eliminarFuera(); " + FOTO_JS,
                          H=h, P=p, M=marcados)
    assert json_js(py) == json_js(js)
    # Solo "__proto__": no hace nada, como JS (sin claves).
    assert json_js(eliminar_varios(t, {}, ["__proto__"])) == json_js(t)


def test_nombres_de_sala_que_faltan(legacy_ediciones):
    """H2: ``salasInfo`` sin la columna: el cambio de sala usa ``entrada.sala`` como «antes» y
    ``''`` como «después»; intercambiar y quitar A3, ``''``."""
    h, p = _grilla(4)
    cfg = _config(4)
    t = trabajo_inicial(h, p, cfg, 2, True)
    es = [e for e in construir_catalogo(h, cfg)["entradas"] if not e["replica"]]
    e = next(x for x in es if salas_libres(h, x["fila"], -1, None, cfg))
    cd = salas_libres(h, e["fila"], -1, None, cfg)[0]["columna"] - 1
    t1 = aplicar_cambio_sala(t, cfg, e, e["paralelo"], cd, {})
    es1 = [x for x in construir_catalogo(t1["grilla"], cfg)["entradas"] if not x["replica"]]
    a, b = next((x, y) for x in es1 for y in es1 if x["fila"] == y["fila"] and x["columna"] < y["columna"])
    op = {"id": a["bloque"], "a": {"e": a, "de": a["columna"]}, "b": {"e": b, "de": b["columna"]}}
    t2 = intercambiar_salas(t1, op, {})
    a2 = next(x for x in construir_catalogo(t2["grilla"], cfg)["entradas"]
              if x["fila"] == a["fila"] and x["columna"] == a["columna"])
    t3 = alternar_a3(t2, a2, a2["paralelo"], {})
    t4 = alternar_a3(t3, a2, a2["paralelo"], {})
    js = legacy_ediciones(
        _preparar_js(cfg, 2, True) + "salasInfo = {}; var pasos = []; "
        "function E(x) { return catalogo.entradas.filter(function (y) { return y.fila === x.fila && y.columna === x.columna; })[0]; } "
        f"aplicarCambioSala(E({a_js(e)}), {a_js(e['paralelo'])}, {cd}); reconstruir(); pasos.push({FOTO_JS}); "
        f"var o = {a_js(op)}; o.a.e = E(o.a.e); o.b.e = E(o.b.e); intercambiarSalas(o); reconstruir(); "
        f"pasos.push({FOTO_JS}); "
        f"[0, 1].forEach(function () {{ var x = E({a_js(a)}); mov = {{ entrada: x, paralelo: x.paralelo, "
        f"idBloque: x.bloque, columna: x.columna }}; alternarA3(); pasos.push({FOTO_JS}); }}); pasos",
        H=h, P=p)
    assert json_js([_foto(t1), _foto(t2), _foto(t3), _foto(t4)]) == json_js(js)
    assert t1["pendientes"][-1]["texto"].split(", sala ")[1].startswith(str(e["sala"]) + " → ")


def test_invertir_con_espacios_de_js(legacy_ediciones):
    """H2: los nombres se recortan con ``trim`` de JS (quita ``\\ufeff`` y no ``\\x1c``)."""
    h, p = _grilla(9)
    cfg = _config(9)
    cat = construir_catalogo(h, cfg)
    e = next(x for x in cat["entradas"] if not x["replica"] and x["actividad"] != "AYUDANTIA")
    paralelos = []
    for valor in ["﻿BETO ,　ANA﻿", "\x1cBETO,\x1dANA\x1f", "\x85ANA, BETO"]:
        h[e["fila"]][e["columna"] + 2] = valor
        t = trabajo_inicial(h, p, cfg, 1, False)
        py = _foto(invertir_profesores(t, cfg, e["paralelo"]))
        js = legacy_ediciones(_preparar_js(cfg, 1, False) + f"invertirProfesores({a_js(e['paralelo'])}); " + FOTO_JS,
                              H=h, P=p)
        assert json_js(py) == json_js(js), repr(valor)
        paralelos.append(py[4][-1]["texto"] if py[4] else None)
    assert paralelos[0] == "ANA, BETO" and paralelos[1] == "\x1dANA\x1f, \x1cBETO"
