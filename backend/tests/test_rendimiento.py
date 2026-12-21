"""Sesión Rendimiento (specs/rendimiento/SPEC.md): cada vía rápida da lo mismo que la general.

Las pruebas de paridad ya comparan el resultado final con el original; aquí se compara cada pieza
nueva con la función que reemplaza, con datos inventados, en el modo antiguo y en los corregidos
(``modoVentanas: "v23"``, ``modoNormalizacion: "v09"``), también en los casos raros donde la vía
rápida tiene que ceder a la general.
"""

from __future__ import annotations

import copy
import math

import pytest
from apoyo_movimientos import grilla_inventada

import motor.fotografia.asignacion as asignacion
from motor.azar import mulberry32
from motor.cambios.pendientes import _con_choque, contexto_de_trabajo, resumen_de_trabajo, trabajo_inicial
from motor.catalogo import construir_catalogo, sumar_ocupacion
from motor.config import config_por_defecto
from motor.fotografia import asignar_alumno, busqueda_local, construir_fotografia, cursos_por_alumno
from motor.fotografia.asignacion import nuevo_memo
from motor.fotografia.enteros import VentanaRapida, clave_rapida, dia_enteros, sumar_ocupacion_rapida, traslape_de
from motor.metricas import VENTANAS_ANTIGUO, VENTANAS_V23, ventana_de_conteos, ventana_dia
from motor.movimientos import aplicar_movimiento, contexto
from motor.movimientos.estado import clonar_estado, mover_en_histograma, mover_en_histograma_ordenado
from motor.metricas import estado_desde_fotografia
from motor.objeto_js import clave_js

MODOS_VENTANAS = (VENTANAS_ANTIGUO, VENTANAS_V23)
CORREGIDO = {"modoNormalizacion": "v09", "modoVentanas": "v23"}


def _conteos(rnd, negativos=False):
    """35 conteos inventados: casi todos 0-2, a veces 3 (traslapes) y, si se pide, alguno negativo."""
    salida = []
    for _ in range(35):
        x = rnd()
        k = 0 if x < 0.55 else 1 if x < 0.85 else 2 if x < 0.95 else 3
        if negativos and rnd() < 0.05:
            k = -1
        salida.append(k)
    return salida


@pytest.mark.parametrize("modo", MODOS_VENTANAS)
def test_dia_enteros_igual_a_ventana_dia(modo):
    rnd = mulberry32(7)
    t = traslape_de(modo)
    for _ in range(3000):
        c = _conteos(rnd, negativos=True)
        for d in range(0, 35, 7):
            r = dia_enteros(c, d, t, modo)
            assert r == ventana_dia(c, d, modo_ventanas=modo) and type(r) is type(ventana_dia(c, d, modo_ventanas=modo))


@pytest.mark.parametrize("modo", MODOS_VENTANAS)
def test_dia_enteros_cede_a_la_general(modo):
    """Una casilla que no es int (None, decimal, bool) o una lista corta van por ``ventana_dia``."""
    t = traslape_de(modo)
    for raro in (None, 1.5, 2.0, True, "1"):
        c = [0, 1, raro, 0, 1, 0, 0]
        assert dia_enteros(c, 0, t, modo) == ventana_dia(c, 0, modo_ventanas=modo)
    corta = [1, 0, 1]
    assert dia_enteros(corta, 0, t, modo) == ventana_dia(corta, 0, modo_ventanas=modo)


@pytest.mark.parametrize("ideal", [4, 2, "3", 0, None])
@pytest.mark.parametrize("modo", MODOS_VENTANAS)
def test_ventana_rapida_igual_a_ventana_de_conteos(modo, ideal):
    rnd = mulberry32(11)
    v = VentanaRapida(ideal, modo)
    for _ in range(500):
        c = _conteos(rnd)
        try:
            esperado = ventana_de_conteos(c, ideal, modo_ventanas=modo)
        except Exception as e:  # noqa: BLE001 — en "v23" una ventana ideal inválida lanza
            with pytest.raises(type(e)):
                VentanaRapida(ideal, modo)(c)
            return
        dias = v.dias(c)
        assert v(c) == esperado == v.penalizada(dias)
        # rehacer solo los días tocados da lo mismo que calcularlos todos
        i = math.floor(rnd() * 35)
        c[i] += 1
        v.actualizar(dias, c, [i])
        assert v.penalizada(dias) == ventana_de_conteos(c, ideal, modo_ventanas=modo)


def test_clave_y_ocupacion_rapidas():
    for x in (0, 7, -3, 2**53, -(2**53), 2**53 + 1, 10**22, 1.0, 2.5, "ICI1111-01", None, True):
        assert clave_rapida(x) == clave_js(x)
    for base in ({"A-01": 3}, {"A-01": 0}, {"A-01": "x"}, {"__proto__": 1}, {}):
        for p in ("A-01", "__proto__", "constructor", 5):
            a, b = dict(base), dict(base)
            sumar_ocupacion(a, p, 1)
            sumar_ocupacion_rapida(b, p, 1)
            assert list(a.items()) == list(b.items())


def test_histograma_ordenado_igual_al_general():
    rnd = mulberry32(3)
    hist = clonar_estado({"histVentanaCruda": {"0": 5, "2": 1, "10": 3, "7": 2}, "histChoques": {"0": 1}})
    h1, h2 = dict(hist["histVentanaCruda"]), dict(hist["histVentanaCruda"])
    for _ in range(400):
        desde = math.floor(rnd() * 12)
        hacia = math.floor(rnd() * 12)
        mover_en_histograma(h1, desde, hacia)
        mover_en_histograma_ordenado(h2, desde, hacia)
        assert list(h1.items()) == list(h2.items())


def _escenario(semilla, extra):
    grilla, pred = grilla_inventada(semilla, salas=5, asignaturas=14, alumnos=150)
    cfg = config_por_defecto()
    cfg.update(extra)
    cat = construir_catalogo(grilla, cfg)
    return grilla, pred, cfg, cat


class _Lista(list):
    """Una lista que no es ``list`` exacta: fuerza la vía general de ``busqueda_local``."""


@pytest.mark.parametrize("extra", [{}, CORREGIDO, {"ventanaIdeal": 1}])
@pytest.mark.parametrize("semilla", [1, 2, 3])
def test_fotografia_rapida_igual_a_la_general(monkeypatch, semilla, extra):
    """La fotografía con memo y vía rápida es la de la vía general, alumno por alumno."""
    _, pred, cfg, cat = _escenario(semilla, extra)
    cursos = cursos_por_alumno(pred, cat, cfg)
    rapida = construir_fotografia(cursos, cat, cfg)
    monkeypatch.setattr(asignacion, "enteros", lambda conteos: False)
    monkeypatch.setattr(asignacion, "nuevo_memo", lambda: None)
    general = construir_fotografia(cursos, cat, cfg)
    assert rapida == general
    assert list(rapida["ocupacion"]) == list(general["ocupacion"])


@pytest.mark.parametrize("modo", MODOS_VENTANAS)
def test_busqueda_local_igual_por_las_dos_vias(modo):
    _, pred, cfg, cat = _escenario(4, {})
    cp, bpp = cat["cursoParalelos"], cat["bloquesPorParalelo"]
    cursos_alumnos = cursos_por_alumno(pred, cat, cfg)
    rnd1, rnd2 = mulberry32(5), mulberry32(5)
    for cursos in cursos_alumnos:
        if not cursos:
            continue
        asig = {clave_js(c): cp[clave_js(c)][0] for c in cursos}
        conteos = [0] * 35
        for p in asig.values():
            for b in bpp[p]:
                conteos[b] += 1
        a1, c1, o1 = dict(asig), list(conteos), {}
        a2, c2, o2 = dict(asig), _Lista(conteos), {}
        busqueda_local(cursos, a1, c1, o1, cp, bpp, 4, rnd1, modo_ventanas=modo, memo=nuevo_memo())
        busqueda_local(cursos, a2, c2, o2, cp, bpp, 4, rnd2, modo_ventanas=modo)
        assert (a1, c1, list(o1.items())) == (a2, list(c2), list(o2.items()))


def test_memo_con_bloques_raros_cede_a_la_general():
    """Un paralelo con bloques raros (texto, decimal, NaN, fuera de rango) da lo mismo con memo."""
    cp = {"A": ["A-01", "A-02"], "B": ["B-01", "B-02"]}
    bpp = {"A-01": [0, "1", 2.5], "A-02": [float("nan"), 3, 40], "B-01": [5, "05", -1], "B-02": [2, 6]}
    cfg = config_por_defecto()
    for _ in range(3):
        o1, o2 = {}, {}
        r1 = asignar_alumno(["A", "B"], cp, bpp, o1, cfg, mulberry32(1), memo=nuevo_memo())
        r2 = asignar_alumno(["A", "B"], cp, bpp, o2, cfg, mulberry32(1))
        assert r1 == r2 and list(o1.items()) == list(o2.items())


@pytest.mark.parametrize("extra", [{}, CORREGIDO])
def test_aplicar_movimiento_reubicando_igual_sin_memo(monkeypatch, extra):
    """``aplicar_movimiento`` reubicando, con memo y vía rápida o sin ellos, da lo mismo."""
    grilla, pred, cfg, cat = _escenario(6, extra)
    foto = construir_fotografia(cursos_por_alumno(pred, cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"],
                                  modo_ventanas=cfg.get("modoVentanas", VENTANAS_ANTIGUO))
    ctx = contexto(cat, foto, cfg)
    paralelo = max(ctx["indice"], key=lambda p: len(ctx["indice"][p]))
    desde = cat["bloquesPorParalelo"][paralelo][0]
    rapidos = [aplicar_movimiento(est, ctx, paralelo, desde, b, {"reubicar": True}) for b in range(35)]
    monkeypatch.setattr(asignacion, "enteros", lambda conteos: False)
    import motor.movimientos.aplicar as aplicar
    monkeypatch.setattr(aplicar, "nuevo_memo", lambda: None)
    monkeypatch.setattr(aplicar, "mover_en_histograma_ordenado", mover_en_histograma)
    generales = [aplicar_movimiento(est, ctx, paralelo, desde, b, {"reubicar": True}) for b in range(35)]
    for r, g in zip(rapidos, generales, strict=True):
        assert r == g
        for k in ("histVentanaCruda", "histChoques"):
            assert list(r["estado"][k]) == list(g["estado"][k])
    assert any(r["reubicaciones"] for r in rapidos)


@pytest.mark.parametrize("replicas", [1, 3, None, 0])
def test_con_choque_igual_al_resumen(replicas):
    grilla, pred, cfg, _ = _escenario(2, {})
    t = trabajo_inicial(grilla, pred, cfg, replicas, True)
    esperado = resumen_de_trabajo(t, contexto_de_trabajo(t, cfg))["alumnosConChoque"]
    assert _con_choque(t) == esperado and type(_con_choque(t)) is type(esperado)
    raro = copy.deepcopy(t)
    raro["estado"]["histChoques"] = {}
    assert _con_choque(raro) == resumen_de_trabajo(raro, contexto_de_trabajo(raro, cfg))["alumnosConChoque"]


def test_verificar_destino_con_antes_da_lo_mismo():
    """``verificar_destino(antes=…)`` con el resumen de la grilla de ahora no reparte dos veces."""
    from motor.cambios import validar_simulacion
    from motor.cambios.grilla import fila_de_bloque, salas_libres
    from motor.cambios.simulacion import simulacion_completa
    from motor.cambios.verificacion import verificar_destino

    grilla, pred, cfg, cat = _escenario(1, CORREGIDO)
    t = trabajo_inicial(grilla, pred, cfg, 2, True)
    ctx = contexto_de_trabajo(t, cfg)
    paralelo = max(ctx["indice"], key=lambda p: len(ctx["indice"][p]))
    e = next(x for x in cat["entradas"] if x["paralelo"] == paralelo and not x["replica"])
    antes = simulacion_completa(grilla, pred, cfg, True, 2)["resumen"]
    probados = 0
    for destino in range(35):
        libres = salas_libres(grilla, fila_de_bloque(grilla, destino), -1, None, cfg)
        if not libres:
            continue
        v = validar_simulacion(grilla, cfg, ctx["recursos"], {"paralelo": paralelo, "fila": e["fila"] + 1,
                                                              "columna": e["columna"] + 1, "destino": destino,
                                                              "columnaDestino": libres[0]["columna"]})
        if "error" in v:
            continue
        sin = verificar_destino(grilla, v["clases"], paralelo, destino, pred, cfg, True, 2, t["fotografia"])
        con = verificar_destino(grilla, v["clases"], paralelo, destino, pred, cfg, True, 2, t["fotografia"],
                                antes=antes)
        assert con == sin
        probados += 1
        if probados == 3:
            break
    assert probados == 3
