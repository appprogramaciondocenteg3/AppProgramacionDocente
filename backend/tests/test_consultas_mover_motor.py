"""Funciones del motor de la Sesión 13e2 (specs/consultas-mover).

``alumnos_en_comun`` se compara en vivo con el cálculo de ``mov.comunes`` de ``elegirClase``
(PF_App.html): el texto del bucle se toma del archivo antiguo y se corre en Node sobre grillas
inventadas. Las demás se prueban contra las portadas de las que salen (``sugerencias``,
``simular_destino``, ``repartir_de_nuevo``, ``estimar_agregar``, ``armar_resumen``) y con casos a mano.
"""

from __future__ import annotations

import pytest

from apoyo import FIXTURES, json_js
from apoyo_diagnosticos import escenario_diag_js, escenario_diag_py, grilla_diagnosticos
from apoyo_movimientos import escenario_b, escenario_py, grilla_inventada
from motor.cambios import (
    contar_cambian, copiar_grilla, estimar_agregar, estimar_por_bloque, fila_de_bloque, repartir_de_nuevo, salas_libres,
    simulacion_completa, mover_juntas, simular_destino, validar_simulacion,
    verificar_destino,
)
from motor.catalogo import construir_catalogo, ocupacion_completa
from motor.movimientos import alumnos_con_choque, alumnos_en_comun, con_quedarian, sugerencias_detalladas
from motor.movimientos.aplicar import aplicar_movimiento
from motor.recursos import construir_recursos
from motor.resumen import armar_resumen


def _bucle_comunes() -> str:
    """El bucle de ``elegirClase`` que arma ``mov.comunes``, tal cual está en PF_App.html."""
    texto = (FIXTURES.parent / "legacy" / "apps-script-2026-12-07" / "PF_App.html").read_text(encoding="utf-8")
    inicio = texto.index("    var suyos = {};", texto.index("function elegirClase("))
    fin = texto.index("    if (!pfEsExterno_(paralelo))", inicio)
    return texto[inicio:fin]


# --- 1. Alumnos con choque que quedarían ---


def test_alumnos_con_choque_a_mano() -> None:
    assert alumnos_con_choque({"conCarga": 10, "histChoques": {"0": 7, "1": 2, "3": 1}}) == 3
    assert alumnos_con_choque({"conCarga": 4, "histChoques": {"2": 4}}) == 4  # nadie sin choque
    assert alumnos_con_choque({"conCarga": 0, "histChoques": {}}) == 0


@pytest.mark.parametrize("semilla", [1, 2, 3])
def test_alumnos_con_choque_es_el_del_resumen(semilla) -> None:
    h, pred = grilla_inventada(semilla)
    extra: dict = {}
    e = escenario_py(h, pred, extra)
    for r in (1, 4):
        resumen = armar_resumen(e["cat"], ocupacion_completa(e["cat"], e["foto"]), e["est"], r, False, 8, e["foto"])
        assert alumnos_con_choque(e["est"]) / r == resumen["alumnosConChoque"]


@pytest.mark.parametrize("semilla", [1, 2])
def test_quedarian_es_el_estado_tras_mover(semilla) -> None:
    """``ahora + delta`` es la cuenta del estado que deja ``aplicar_movimiento``, con y sin reubicar."""
    h, pred = grilla_inventada(semilla)
    extra: dict = {}
    e = escenario_py(h, pred, extra)
    ctx, estado = e["ctx"], e["est"]
    ahora = alumnos_con_choque(estado)
    paralelo = next(p for p, b in ctx["bloquesPorParalelo"].items() if b)
    desde = ctx["bloquesPorParalelo"][paralelo][0]
    for reubicar in (False, True):
        lista = sugerencias_detalladas(estado, ctx, paralelo, desde, 35, {"reubicar": reubicar}, modo="v07")
        con = con_quedarian(lista, ahora)
        assert [{k: v for k, v in s.items() if k != "alumnosConChoqueDespues"} for s in con] == lista
        assert all("alumnosConChoqueDespues" not in s for s in lista)  # no modifica las recibidas
        for s in con:
            mov = aplicar_movimiento(estado, ctx, paralelo, desde, s["idHasta"], {"reubicar": reubicar})
            assert s["alumnosConChoqueDespues"] == alumnos_con_choque(mov["estado"])


# --- 2. Alumnos en común ---


def test_en_comun_a_mano() -> None:
    indice = {"A-01": [0, 1, 2], "B-01": [1, 2, 3], "C-01": [4], "D-01": [2, 2]}
    assert alumnos_en_comun(indice, ["A-01", "B-01", "C-01", "D-01"], "A-01") == {"B-01": 2, "D-01": 2}
    assert alumnos_en_comun(indice, ["D-01", "B-01"], "B-01") == {"D-01": 2}  # el orden de ``paralelos``
    assert alumnos_en_comun(indice, ["A-01", "C-01"], "Z-01") == {}  # sin alumnos
    with pytest.raises(NotImplementedError):
        alumnos_en_comun(indice, ["A-01"], "constructor")


@pytest.mark.parametrize("semilla", [1, 2, 3])
def test_en_comun_en_vivo(semilla, legacy_consultas) -> None:
    h, pred, extra = grilla_diagnosticos(semilla)
    e = escenario_diag_py(h, pred, extra)
    cat, ctx = e["cat"], e["ctx"]
    elegidos = cat["paralelos"][:4]
    py = [alumnos_en_comun(ctx["indice"], cat["paralelos"], p) for p in elegidos]
    js = legacy_consultas(escenario_diag_js(h, pred, extra)
                          + f"var ELEGIDOS = {json_js(elegidos)};"
                          + "ELEGIDOS.map(function (paralelo) { var mov = {};" + _bucle_comunes()
                          + " return mov.comunes; })")
    assert json_js(py) == json_js(js)
    assert any(py)  # que el caso cubra algo


# --- 3. Cuántos cambian de paralelo al repartir ---


def test_contar_cambian_a_mano() -> None:
    actual = [["A-01", "B-01"], None, ["C-01"], ["D-01"]]
    assert contar_cambian([["A-01", "B-01"], [], ["C-02"], ["D-01"]], actual) == 1  # None y [] son iguales
    assert contar_cambian([["A-01", "B-01"], [], ["C-01"], ["D-01"], ["E-01"]], actual) == 1  # uno más
    assert contar_cambian([["B-01", "A-01"]], actual) == 1  # otro orden es otra lista, como el original


def _caso_mover(semilla: int):
    h, pred = grilla_inventada(semilla, alumnos=80)
    extra = {}
    e = escenario_py(h, pred, extra)
    cfg, cat = e["cfg"], e["ctx"]["catalogo"]
    rec = construir_recursos(h, cat, cfg.get("horasMallas"))
    for x in cat["entradas"]:
        if x["replica"]:
            continue
        for destino in range(35):
            fd = fila_de_bloque(h, destino)
            if fd < 0 or destino in cat["bloquesPorParalelo"][x["paralelo"]]:
                continue
            libres = salas_libres(h, fd, -1, None, cfg)
            if not libres:
                continue
            v = validar_simulacion(h, cfg, rec, {"paralelo": x["paralelo"], "fila": x["fila"] + 1,
                                                 "columna": x["columna"] + 1, "destino": destino,
                                                 "columnaDestino": libres[0]["columna"]})
            if "error" not in v:
                return h, pred, cfg, x, destino, v
    raise AssertionError("sin movimiento posible")


@pytest.mark.parametrize("semilla", [1, 2, 3])
def test_verificar_destino_da_lo_de_simular_destino(semilla) -> None:
    h, pred, cfg, x, destino, v = _caso_mover(semilla)
    actual = simulacion_completa(h, pred, cfg, False, 3)["fotografia"]
    r = verificar_destino(h, v["clases"], x["paralelo"], destino, pred, cfg, False, 3, actual)
    viejo = simular_destino(h, v, x["paralelo"], destino, pred, cfg, False, 3, clases=v["clases"])
    assert json_js({k: r[k] for k in viejo}) == json_js(viejo)
    assert r["deltaChoques"] == r["despues"]["choques"] - r["antes"]["choques"]
    # cambian es el de repartir_de_nuevo sobre la grilla movida
    movida, _, _ = mover_juntas(copiar_grilla(h), v["clases"], fila_de_bloque(h, destino), x["paralelo"], cfg)
    assert r["cambian"] == repartir_de_nuevo(construir_catalogo(movida, {**cfg, "usarBusquedaLocal": False}),
                                             pred, cfg, False, actual)["cambian"]


def test_verificar_destino_con_el_escenario_b() -> None:
    h, pred, extra = escenario_b()
    e = escenario_py(h, pred, extra)
    cfg, cat = e["cfg"], e["ctx"]["catalogo"]
    x = next(y for y in cat["entradas"] if y["paralelo"] == "CCC3003-01" and y["bloque"] == 1)
    rec = construir_recursos(h, cat, cfg.get("horasMallas"))
    v = validar_simulacion(h, cfg, rec, {"paralelo": "CCC3003-01", "fila": x["fila"] + 1, "columna": x["columna"] + 1,
                                         "destino": 9, "columnaDestino": x["columna"] + 1})
    actual = simulacion_completa(h, pred, cfg, False, 1)["fotografia"]
    r = verificar_destino(h, v["clases"], "CCC3003-01", 9, pred, cfg, False, 1, actual)
    assert (r["delta"], r["deltaChoques"]) == (-1, -1)


# --- 4. Estimación por bloque de agregar ---


@pytest.mark.parametrize("semilla", [1, 2])
def test_estimar_por_bloque(semilla) -> None:
    h, pred = grilla_inventada(semilla)
    extra: dict = {}
    ctx = escenario_py(h, pred, extra)["ctx"]
    paralelo = max(ctx["indice"], key=lambda p: len(ctx["indice"][p]))
    ids = [b for b in range(35) if b not in ctx["bloquesPorParalelo"][paralelo]]
    r = estimar_por_bloque(ctx, paralelo, ids, 4)
    assert r == [{"bloque": b, "alumnos": estimar_agregar(ctx, paralelo, b, 4)} for b in ids]
    assert any(x["alumnos"] > 0 for x in r)
