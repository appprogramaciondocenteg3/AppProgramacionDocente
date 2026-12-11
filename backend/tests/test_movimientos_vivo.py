"""Movimientos comparados en vivo con PF_Todo.gs (Node): los 35 destinos, no solo los 5 de G-09/G-10.

Cada caso arma el escenario por separado en Python (``escenario_py``) y en Node
(``escenario_js``) desde la misma grilla y compara con ``json_js`` (con orden de claves).
Datos inventados: ``fixtures/escenario-b`` y ``grilla_inventada``.
"""

from __future__ import annotations

import math

import pytest

from apoyo import a_js, json_js, pf_fixture
from apoyo_movimientos import escenario_b, escenario_js, escenario_py, grilla_inventada
from motor.azar import mulberry32
from motor.metricas import estado_desde_fotografia
from motor.movimientos import (aplicar_movimiento, bloques_con_movimiento, bloques_del_paralelo, cambios_desde_foto,
                               choques_del_paralelo, choques_por_bloque, conflictos_del_bloque,
                               conflictos_del_paralelo, contexto, mejor_destino, mover_en_histograma,
                               ordenar_sugerencias, preparar_movimiento, resumen_tras_movimiento, sugerencias)

_JS_ANALISIS = """function analisis(p) {
  var pb = m.pfChoquesPorBloque_(ctx, p), bl = ctx.bloquesPorParalelo[p] || [];
  return [m.pfChoquesDelParalelo_(ctx, p), m.pfConflictosDelParalelo_(ctx, p, 8), pb,
          bl.map(function (b) { return m.pfConflictosDelBloque_(ctx, p, b, 8); }),
          m.pfBloquesDelParalelo_(ctx, p, bl[0], pb), m.pfConflictosDelParalelo_(ctx, p, 100000)];
}"""


def _analisis_py(ctx, p):
    pb = choques_por_bloque(ctx, p)
    bl = ctx["bloquesPorParalelo"].get(p) or []
    return [choques_del_paralelo(ctx, p), conflictos_del_paralelo(ctx, p, 8), pb,
            [conflictos_del_bloque(ctx, p, b, 8) for b in bl], bloques_del_paralelo(ctx, p, bl[0] if bl else None, pb),
            conflictos_del_paralelo(ctx, p, 100000)]


def _comparar_todo(legacy_js, h, p, extra, supuestos=(None,)):
    """Sugerencias (35 destinos) de cada paralelo desde cada uno de sus bloques, sin y con
    reubicar, mejor destino, aplicar a destinos raros y el análisis de cada paralelo."""
    py = escenario_py(h, p, extra)
    ctx, est = py["ctx"], py["est"]
    pars = list(ctx["bloquesPorParalelo"])
    casos = [(q, b, r, s) for q in pars for b in ctx["bloquesPorParalelo"][q] for r in (False, True) for s in supuestos]
    raros = [-1, 0, 7, 34, 35, 40]
    js = legacy_js(f"""(function () {{ {escenario_js(h, p, extra)} {_JS_ANALISIS}
      var C = {a_js(casos)}, PS = {a_js(pars)}, R = {a_js(raros)};
      return {{
        sug: C.map(function (c) {{ return m.pfSugerencias_(est, ctx, c[0], c[1], 35, {{ reubicar: c[2], profesorSupuesto: c[3] }}); }}),
        mejor: PS.map(function (q) {{ return [m.pfMejorDestino_(est, ctx, q), m.pfMejorDestino_(est, ctx, q, {{ reubicar: true }})]; }}),
        ana: PS.map(analisis),
        ap: PS.map(function (q) {{ var o = (ctx.bloquesPorParalelo[q] || [0])[0];
          return R.map(function (d) {{ return [m.pfAplicarMovimiento_(est, ctx, q, o, d, {{ reubicar: true }}),
                                               m.pfAplicarMovimiento_(est, ctx, q, 3, d)]; }}); }}),
        ctx: [ctx.indice, ctx.ocupacion, est]
      }};
    }})()""")
    assert json_js([ctx["indice"], ctx["ocupacion"], est]) == json_js(js["ctx"])
    for c, j in zip(casos, js["sug"], strict=True):
        assert json_js(sugerencias(est, ctx, c[0], c[1], 35, {"reubicar": c[2], "profesorSupuesto": c[3]})) \
            == json_js(j), c
    for q, j in zip(pars, js["mejor"], strict=True):
        assert json_js([mejor_destino(est, ctx, q), mejor_destino(est, ctx, q, {"reubicar": True})]) == json_js(j), q
    for q, j in zip(pars, js["ana"], strict=True):
        assert json_js(_analisis_py(ctx, q)) == json_js(j), q
    for q, j in zip(pars, js["ap"], strict=True):
        o = (ctx["bloquesPorParalelo"].get(q) or [0])[0]
        py_ap = [[aplicar_movimiento(est, ctx, q, o, d, {"reubicar": True}), aplicar_movimiento(est, ctx, q, 3, d)]
                 for d in raros]
        assert json_js(py_ap) == json_js(j), q
    return py, len(casos)


@pytest.mark.parametrize("semilla, local", [(12345, True), (12345, False), (7, True)])
def test_escenario_b_todos_los_paralelos_y_destinos(legacy_js, semilla, local):
    h, p, extra = escenario_b()
    extra = dict(extra, semilla=semilla, usarBusquedaLocal=local)
    _, n = _comparar_todo(legacy_js, h, p, extra, supuestos=(None, "BETO"))
    assert n > 0


@pytest.mark.parametrize("semilla", [0, 1, 2, 5, 11, 17])
def test_grillas_inventadas_igual_a_node(legacy_js, semilla):
    h, p = grilla_inventada(semilla, alumnos=50)
    protegidos = [["Ju 7 - 8"], [], ["Lu 1 - 2", "Mi 5-6", "Xx 1 - 2"]][semilla % 3]
    extra = {"semilla": 1000 + semilla, "ventanaIdeal": [4, 2, 4][semilla % 3], "usarBusquedaLocal": semilla % 2 == 0,
             "bloquesProtegidos": protegidos}
    py, _ = _comparar_todo(legacy_js, h, p, extra, supuestos=(None, "CARLA"))
    assert any(es for es in py["ctx"]["indice"]), "la grilla debe tener inscritos"


def test_grilla_grande_dos_paralelos_igual_a_node(legacy_js):
    """2 000 alumnos (como la medición de D2): dos paralelos, 35 destinos, sin y con reubicar."""
    h, p = grilla_inventada(99, salas=8, asignaturas=30, alumnos=2000)
    extra = {"semilla": 4242, "ventanaIdeal": 4, "usarBusquedaLocal": True}
    py = escenario_py(h, p, extra)
    ctx, est = py["ctx"], py["est"]
    pars = sorted(ctx["indice"], key=lambda q: -len(ctx["indice"][q]))[:2]
    casos = [(q, ctx["bloquesPorParalelo"][q][0], r) for q in pars for r in (False, True)]
    js = legacy_js(f"""(function () {{ {escenario_js(h, p, extra)}
      return {a_js(casos)}.map(function (c) {{ return m.pfSugerencias_(est, ctx, c[0], c[1], 35, {{ reubicar: c[2] }}); }});
    }})()""")
    for c, j in zip(casos, js, strict=True):
        s = sugerencias(est, ctx, c[0], c[1], 35, {"reubicar": c[2]})
        assert json_js(s) == json_js(j), c
    assert any(s["reubicados"] for s in sugerencias(est, ctx, pars[0], casos[0][1], 35, {"reubicar": True}))


# --- invariante: incremental == recálculo completo ---


@pytest.mark.parametrize("semilla", range(8))
def test_incremental_igual_a_recalculo(semilla):
    """El estado de ``aplicar_movimiento`` es el de recalcular todo con los bloques nuevos y
    la fotografía con las reubicaciones (R-MOV-02), en movimientos al azar. Se cumple en
    todos los casos probados (también con destinos fuera de 0…34 y orígenes ajenos)."""
    h, p = grilla_inventada(semilla + 300, alumnos=60)
    py = escenario_py(h, p, {"semilla": semilla, "ventanaIdeal": 4, "usarBusquedaLocal": semilla % 2 == 1})
    ctx, est = py["ctx"], py["est"]
    rnd = mulberry32(semilla)
    pars = list(ctx["bloquesPorParalelo"])
    for _ in range(60):
        q = pars[math.floor(rnd() * len(pars))]
        bl = ctx["bloquesPorParalelo"][q]
        desde = bl[math.floor(rnd() * len(bl))] if rnd() < 0.9 else math.floor(rnd() * 35)
        hasta = math.floor(rnd() * 37) - 1
        for reubicar in (False, True):
            mov = aplicar_movimiento(est, ctx, q, desde, hasta, {"reubicar": reubicar})
            foto = list(ctx["fotografia"])
            for r in mov["reubicaciones"]:
                foto[r["alumno"]] = r["paralelos"]
            completo = estado_desde_fotografia(foto, mov["bloquesPorParalelo"], 4)
            assert json_js(mov["estado"]) == json_js(completo), (q, desde, hasta, reubicar)
            con_choque = lambda e: e["conCarga"] - (e["histChoques"].get("0") or 0)  # noqa: E731
            assert mov["resumen"]["deltaAlumnosConChoque"] == con_choque(completo) - con_choque(est)


# --- runTestsPF entero contra Node: aplicar, preparar, sugerencias y vista previa ---


def test_fixture_de_runtests_igual_a_node(legacy_js):
    from test_movimientos import MATRICULA  # pfMatriculaFixture_
    from motor.catalogo import construir_catalogo
    from motor.config import config_por_defecto
    from motor.fotografia import construir_fotografia, cursos_por_alumno
    from motor.recursos import construir_recursos

    cfg = config_por_defecto()
    cat = construir_catalogo(pf_fixture(), cfg)
    foto = construir_fotografia(cursos_por_alumno(MATRICULA, cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], 4)
    ctx = contexto(cat, foto, cfg, construir_recursos(pf_fixture(), cat))
    ctx.update(estado=est, replicas=1, busquedaLocal=True)
    js = legacy_js("""(function () {
      var cfg = m.pfConfigPorDefecto(), cat = m.pfConstruirCatalogo_(m.pfFixture_(), cfg);
      var foto = m.pfConstruirFotografia_(m.pfCursosPorAlumno_(m.pfMatriculaFixture_(), cat, cfg), cat, cfg).fotografia;
      var est = m.pfEstadoDesdeFotografia_(foto, cat.bloquesPorParalelo, cfg.ventanaIdeal);
      var ctx = m.pfContexto_(cat, foto, cfg, m.pfRecursos_(m.pfFixture_(), cat));
      ctx.estado = est; ctx.replicas = 1; ctx.busquedaLocal = true;
      return [m.pfAplicarMovimiento_(est, ctx, "ICI2222-01", 1, 0), m.pfAplicarMovimiento_(est, ctx, "ICI2222-01", 1, 0, { reubicar: true }),
              m.pfAplicarMovimiento_(est, ctx, "ICI3333-01", 4, 0, { reubicar: true }), m.pfPrepararMovimiento_(ctx, "ICI2222-01", 1),
              m.pfSugerencias_(est, ctx, "ICI1111-01", 0, 35), m.pfSugerencias_(est, ctx, "ICI2222-01", 1, 35, { reubicar: true }),
              m.pfSugerencias_(est, ctx, "ICI2222-01", 1), m.pfSugerencias_(est, ctx, "ICI2222-01", 1, 0), m.pfSugerencias_(est, ctx, "ICI2222-01", 1, -3),
              m.pfResumenTrasMovimiento_(ctx, "ICI2222-01", 1, 0, false), m.pfResumenTrasMovimiento_(ctx, "ICI2222-01", 1, 0, true),
              m.pfAplicarMovimiento_(est, ctx, "ICI2222-01", 1, 1), m.pfAplicarMovimiento_(est, ctx, "NOEXISTE-01", 1, 2, { reubicar: true }),
              m.pfSugerencias_(est, ctx, "NOEXISTE-01", 5, 35), m.pfMejorDestino_(est, ctx, "NOEXISTE-01"),
              m.pfAplicarMovimiento_(est, ctx, "ICI2222-01", 5, 5, { reubicar: true }), m.pfSugerencias_(est, ctx, "ICI2222-01", 40, 35, { reubicar: true }),
              m.pfSugerencias_(est, ctx, "ICI2222-01", -1, 35),
              m.pfAplicarMovimiento_(est, ctx, "ICI2222-01", 1, 0, { prep: m.pfPrepararMovimiento_(ctx, "ICI2222-01", 5) }),
              m.pfAplicarMovimiento_(est, ctx, "ICI2222-01", 1, 0, { prep: m.pfPrepararMovimiento_(ctx, "ICI2222-01", 1), reubicar: 1 })];
    })()""")
    py = [aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0), aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0, {"reubicar": True}),
          aplicar_movimiento(est, ctx, "ICI3333-01", 4, 0, {"reubicar": True}), preparar_movimiento(ctx, "ICI2222-01", 1),
          sugerencias(est, ctx, "ICI1111-01", 0, 35), sugerencias(est, ctx, "ICI2222-01", 1, 35, {"reubicar": True}),
          sugerencias(est, ctx, "ICI2222-01", 1), sugerencias(est, ctx, "ICI2222-01", 1, 0),
          sugerencias(est, ctx, "ICI2222-01", 1, -3),
          resumen_tras_movimiento(ctx, "ICI2222-01", 1, 0, False), resumen_tras_movimiento(ctx, "ICI2222-01", 1, 0, True),
          aplicar_movimiento(est, ctx, "ICI2222-01", 1, 1),
          aplicar_movimiento(est, ctx, "NOEXISTE-01", 1, 2, {"reubicar": True}),
          sugerencias(est, ctx, "NOEXISTE-01", 5, 35), mejor_destino(est, ctx, "NOEXISTE-01"),
          aplicar_movimiento(est, ctx, "ICI2222-01", 5, 5, {"reubicar": True}),
          sugerencias(est, ctx, "ICI2222-01", 40, 35, {"reubicar": True}), sugerencias(est, ctx, "ICI2222-01", -1, 35),
          aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0, {"prep": preparar_movimiento(ctx, "ICI2222-01", 5)}),
          aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0, {"prep": preparar_movimiento(ctx, "ICI2222-01", 1), "reubicar": 1})]
    for i, (a, b) in enumerate(zip(py, js, strict=True)):
        assert json_js(a) == json_js(b), i


# --- casos límite ---


def test_choques_triples_y_bloques_a_mano(legacy_js):
    """Tres clases en un bloque, un paralelo sin alumnos, un origen que no es del paralelo."""
    foto = [["A-01", "B-01", "C-01"], ["A-01", "B-01"], ["C-01"], [], None, ["A-01", "A-01"]]
    bpp = {"A-01": [3, 10], "B-01": [3, 10], "C-01": [3, 4, 11], "D-01": [5]}
    cat = {"bloquesPorParalelo": bpp, "cursoParalelos": {"A": ["A-01"], "B": ["B-01"], "C": ["C-01"], "D": ["D-01"]},
           "paralelos": list(bpp), "entradas": []}
    ctx = contexto(cat, foto, None, None)
    est = estado_desde_fotografia(foto, bpp, 4)
    js = legacy_js(f"""(function () {{
      var cat = {a_js(cat)}, foto = {a_js(foto)}, ctx = m.pfContexto_(cat, foto, null, null);
      var est = m.pfEstadoDesdeFotografia_(foto, cat.bloquesPorParalelo, 4); {_JS_ANALISIS}
      return [est, ctx.indice, ["A-01", "C-01", "D-01"].map(analisis),
              [3, 10, 4, 6].map(function (o) {{ return m.pfSugerencias_(est, ctx, "A-01", o, 35, {{ reubicar: true }}); }}),
              m.pfSugerencias_(est, ctx, "D-01", 5, 35), m.pfMejorDestino_(est, ctx, "A-01"), m.pfMejorDestino_(est, ctx, "C-01")];
    }})()""")
    py = [est, ctx["indice"], [_analisis_py(ctx, q) for q in ("A-01", "C-01", "D-01")],
          [sugerencias(est, ctx, "A-01", o, 35, {"reubicar": True}) for o in (3, 10, 4, 6)],
          sugerencias(est, ctx, "D-01", 5, 35), mejor_destino(est, ctx, "A-01"), mejor_destino(est, ctx, "C-01")]
    assert json_js(py) == json_js(js)
    # [OBS] El alumno 5 repite A-01: está dos veces en el índice y cuenta dos veces (2 + 2 + 2·(1 + 1)·…).
    assert ctx["indice"]["A-01"] == [0, 1, 5, 5]
    assert choques_del_paralelo(ctx, "A-01") == {"choques": 9, "alumnos": 4}


def test_mover_en_histograma_igual_a_node(legacy_js):
    casos = [({"0": 2, "7": 1}, 0, 7), ({"0": 1, "7": 1}, 0, 7), ({"0": 1}, 0, 0), ({"3": 1, "1": 2}, 3, 2),
             ({"0": 1}, 5, 2), ({"5": 0}, 5, 5), ({"2": 1, "x": 1}, "x", 4)]
    js = legacy_js(f"""{a_js(casos)}.map(function (c) {{ var h = c[0]; m.pfMoverEnHistograma_(h, c[1], c[2]); return h; }})""")
    for (h, a, b), j in zip(casos, js, strict=True):
        h = dict(h)
        mover_en_histograma(h, a, b)
        assert json_js(h) == json_js(j)


def test_bloques_con_movimiento_igual_a_node(legacy_js):
    bpp = {"A-01": [3, 10], "B-01": [], "5": [7]}
    casos = [("A-01", 3, 10), ("A-01", 3, 3), ("A-01", 4, 1), ("A-01", 10, 40), ("B-01", 1, 2), ("Z-01", 1, -1),
             ("5", 7, 0)]
    js = legacy_js(f"""(function () {{ var bpp = {a_js(bpp)};
      return {a_js(casos)}.map(function (c) {{ return m.pfBloquesConMovimiento_(bpp, c[0], c[1], c[2]); }}); }})()""")
    for c, j in zip(casos, js, strict=True):
        assert json_js(bloques_con_movimiento(bpp, *c)) == json_js(j), c
    # Con NaN el orden no lo fija el estándar (H8): valor escrito (V8 14.6; Node 22.23.5 da lo mismo).
    con_nan = bloques_con_movimiento(bpp, "A-01", 3, math.nan)["A-01"]
    assert con_nan[0] == 10 and math.isnan(con_nan[1]) and len(con_nan) == 2


def test_cambios_desde_foto_igual_a_node(legacy_js):
    rnd = mulberry32(31)
    casos = []
    for _ in range(40):
        foto, ahora = {}, {}
        for i in range(math.floor(rnd() * 6)):
            p = ["Z-01", "A-02", "a-01", "Ñ-01", "10", "2", "B-01"][math.floor(rnd() * 7)]
            ahora[p] = [math.floor(rnd() * 35) for _ in range(math.floor(rnd() * 4))]
            if rnd() < 0.7:
                foto[p] = [math.floor(rnd() * 35) for _ in range(math.floor(rnd() * 4))]
        casos.append((foto, ahora))
    js = legacy_js(f"""{a_js(casos)}.map(function (c) {{ return m.pfCambiosDesdeFoto_(c[0], c[1]); }})""")
    for (f, a), j in zip(casos, js, strict=True):
        assert json_js(cambios_desde_foto(f, a)) == json_js(j)
    assert cambios_desde_foto({}, {"A-01": [1]}) == [{"paralelo": "A-01", "antes": [], "ahora": ["Lu 3 - 4"]}]


def test_comparador_con_nan_h8():
    """Con ``NaN`` en un delta el comparador no es un orden: se reproduce el algoritmo de V8
    (H8). Valor escrito, comprobado en Node 22.23.5: con menos de 8 elementos V8 hace
    inserción binaria y el `NaN` (nunca < 0) deja cada elemento donde llega."""
    nan = math.nan
    lista = [{"conflictos": [], "deltaAlumnosConChoque": d, "deltaVentanaCruda": 0, "deltaChoques": 0, "hacia": h}
             for d, h in ((2, "a"), (nan, "b"), (1, "c"), (0, "d"), (nan, "e"))]
    assert [s["hacia"] for s in ordenar_sugerencias(lista)] == ["a", "b", "d", "c", "e"]


def test_ids_de_bloque_como_texto_lanzan():
    """Aviso 3 de la revisión de la Sesión 9: en JS «4» no es === 4; el motor exige números."""
    h, p, extra = escenario_b()
    py = escenario_py(h, p, dict(extra, usarBusquedaLocal=True))
    for llamada in (lambda: sugerencias(py["est"], py["ctx"], "CCC3003-01", "1", 5),
                    lambda: aplicar_movimiento(py["est"], py["ctx"], "CCC3003-01", 1, "4"),
                    lambda: preparar_movimiento(py["ctx"], "CCC3003-01", None),
                    lambda: aplicar_movimiento(py["est"], py["ctx"], "CCC3003-01", True, 4)):
        with pytest.raises(TypeError):
            llamada()


def test_firma_de_la_memoria_ordenada_por_utf16(legacy_js):
    """La elección se recuerda por combinación de asignaturas ordenada con ``sort()`` de JS
    (UTF-16): alumnos con las mismas asignaturas en otro orden la comparten. «ｚ» (U+FF5A)
    va antes que «😀» en UTF-16 y después por punto de código."""
    cp = {"😀A": ["😀A-01", "😀A-02"], "ｚB": ["ｚB-01", "ｚB-02"], "C": ["C-01", "C-02", "C-03"]}
    bpp = {"😀A-01": [1], "😀A-02": [3], "ｚB-01": [8], "ｚB-02": [15], "C-01": [2], "C-02": [9], "C-03": [5]}
    rnd = mulberry32(5)
    foto = []
    for i in range(40):
        a = ["😀A-01", "ｚB-01", ["C-01", "C-02", "C-03"][i % 3]]  # el movimiento a 8 o a 2 los hace chocar
        if rnd() < 0.5:
            a = [a[1], a[0], a[2]]
        if rnd() < 0.3:
            a = [a[2], a[0], a[1]]
        foto.append(a)
    cat = {"bloquesPorParalelo": bpp, "cursoParalelos": cp, "paralelos": list(bpp), "entradas": []}
    casos = [(q, d, s, local) for q in ("😀A-01", "ｚB-01") for d in (2, 8, 1, 9) for s in (1, 77) for local in (True, False)]
    js = legacy_js(f"""(function () {{ var cat = {a_js(cat)}, foto = {a_js(foto)};
      return {a_js(casos)}.map(function (c) {{
        var cfg = m.pfConfigPorDefecto(); cfg.semilla = c[2]; cfg.usarBusquedaLocal = c[3];
        var ctx = m.pfContexto_(cat, foto, cfg, null), est = m.pfEstadoDesdeFotografia_(foto, cat.bloquesPorParalelo, 4);
        return m.pfAplicarMovimiento_(est, ctx, c[0], 1, c[1], {{ reubicar: true }}); }}); }})()""")
    from motor.config import config_por_defecto
    for c, j in zip(casos, js, strict=True):
        cfg = dict(config_por_defecto(), semilla=c[2], usarBusquedaLocal=c[3])
        ctx = contexto(cat, foto, cfg, None)
        mov = aplicar_movimiento(estado_desde_fotografia(foto, bpp, 4), ctx, c[0], 1, c[1], {"reubicar": True})
        assert json_js(mov) == json_js(j), c
    assert any(j["resumen"]["reubicados"] for j in js)


def test_bloques_del_paralelo_entradas_raras(legacy_js):
    """Réplicas fuera, actividades sin nombre en la tabla, sin sala, repetidas y en dos salas."""
    def e(bloque, actividad, sala, replica=False, paralelo="A-01"):
        return {"paralelo": paralelo, "bloque": bloque, "actividad": actividad, "profesor": "", "sala": sala,
                "fila": 0, "columna": 0, "replica": replica}
    entradas = [e(8, "CATEDRA", "S1"), e(8, "CATEDRA", "S1"), e(8, "TALLER", "S2"), e(3, "SEMINARIO", "S1"),
                e(3, "", ""), e(20, "LABORATORIO", "S9", replica=True), e(3, "ÁRBOL ΣΑΣ", "S3"),
                e(30, "AYUDANTIA", "S1", paralelo="B-01"), e(0, "x", "S1")]
    cat = {"bloquesPorParalelo": {"A-01": [0, 3, 8]}, "cursoParalelos": {}, "paralelos": ["A-01"], "entradas": entradas}
    ctx = contexto(cat, [["A-01"]], None, None)
    porb = {3: {"choques": 2, "alumnos": 5}, 8: {"choques": 0, "alumnos": 0}}
    js = legacy_js(f"""(function () {{ var ctx = m.pfContexto_({a_js(cat)}, [["A-01"]], null, null);
      return [m.pfBloquesDelParalelo_(ctx, "A-01", 3, {{ 3: {{ choques: 2, alumnos: 5 }}, 8: {{ choques: 0, alumnos: 0 }} }}),
              m.pfBloquesDelParalelo_(ctx, "A-01", 99), m.pfBloquesDelParalelo_(ctx, "B-01", 30, null),
              m.pfBloquesDelParalelo_({{ catalogo: null }}, "A-01", 3)]; }})()""")
    py = [bloques_del_paralelo(ctx, "A-01", 3, porb), bloques_del_paralelo(ctx, "A-01", 99),
          bloques_del_paralelo(ctx, "B-01", 30, None), bloques_del_paralelo({"catalogo": None}, "A-01", 3)]
    assert json_js(py) == json_js(js)
    assert [b["idBloque"] for b in py[0]] == [0, 3, 8]
