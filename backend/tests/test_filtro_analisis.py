"""Funciones puras de PF_Io de la Sesión 13b2, en vivo con PF_Todo.gs (Node): la nota de una
excluida, la demanda sin paralelo, los datos del filtro de asignaturas, dónde está un paralelo y
el análisis armado. Datos inventados; se compara con el orden de las claves (``json_js``).
"""

from __future__ import annotations

import copy

import pytest

from apoyo import a_js, json_js, pf_fixture
from apoyo_diagnosticos import escenario_diag_js, escenario_diag_py, grilla_diagnosticos
from apoyo_movimientos import escenario_b, escenario_js, escenario_py, grilla_inventada
from motor.catalogo import (construir_catalogo, datos_filtro_asignaturas, demanda_sin_paralelo, nota_excluida)
from motor.config import config_por_defecto
from motor.diagnosticos import armar_analisis
from motor.formato import fmt
from motor.metricas import estado_desde_fotografia
from motor.movimientos import ubicar_paralelo


def _cfg(**extra):
    return {**config_por_defecto(), **extra}


# --- nota_excluida ---

_EXCLUIDAS = [{"motivo": "paralelo", "texto": "ICI1458-5"}, {"motivo": "paralelo", "texto": "ICI1458-5", "curso": "ICI1458"},
              {"motivo": "asignatura", "texto": "ICI4444-1", "curso": "ICI4444"}, {"motivo": "asignatura", "texto": "RESERVADO"}]


@pytest.mark.parametrize("extra", [{}, {"nombresAsignaturas": {"ICI1458": "Cálculo"}, "hojaAsignaturasUsada": "Asignaturas2027-1"},
                                   {"nombresAsignaturas": None, "hojaCursos": "Otra", "columnaParaleloCursos": "Z"}])
def test_nota_excluida_como_node(legacy_js, extra) -> None:
    js = legacy_js(f"{a_js(_EXCLUIDAS)}.map(function (e) {{ return m.pfNotaExcluida_({a_js(_cfg(**extra))}, e); }})")
    assert [nota_excluida(_cfg(**extra), e) for e in _EXCLUIDAS] == js


def test_nota_excluida_de_runtests() -> None:
    assert nota_excluida(config_por_defecto(), {"motivo": "paralelo", "texto": "ICI1458-5"}) == (
        "ICI1458-5 no está en CursosYProfes (columna D): quizás no se dicte. No se considera en la simulación de choques.")


# --- demanda y filtro ---


def _texto_filtro(cfg, cat, sin, replicas) -> str:
    """El aviso del original armado solo con ``datos_filtro_asignaturas``: si coincide, no falta ningún dato."""
    d = datos_filtro_asignaturas(cfg, cat, sin)
    if d is None:
        return f"No encontré la hoja de asignaturas del semestre: se simuló con todo lo que hay en {cfg['hojaHorarios']}."
    r = replicas or 1
    puntos = lambda lista, n: "…" if len(lista) > n else ""  # noqa: E731
    t = f"Simulación con las asignaturas de {d['hoja']} ({d['asignaturas']} con paralelos en el horario)."
    if d["fuera"]:
        t += (f"\nNo están en {d['hoja']}, pintadas en lila ({len(d['fuera'])}): " + ", ".join(d["fuera"][:8])
              + puntos(d["fuera"], 8) + ".")
    if d["dudosos"]:
        t += (f"\nParalelos que no están en {cfg['hojaCursos']} (quizás no se dicten), pintados en azul "
              f"({sum(len(x['numeros']) for x in d['dudosos'])}): "
              + ", ".join(f"{x['curso']} [{','.join(x['numeros'])}]" for x in d["dudosos"][:10]) + puntos(d["dudosos"], 10) + ".")

    def lista(xs):
        return ", ".join(x["curso"] + (f" ({fmt(x['pedidos'] / r)} alumnos)" if x["pedidos"] else "") for x in xs[:8]) + puntos(xs, 8)

    con = [x for x in d["sinParalelo"] if x["paralelosFuera"]]
    nada = [x for x in d["sinParalelo"] if not x["paralelosFuera"]]
    if con:
        t += (f"\n⚠ Quedaron sin ningún paralelo en la simulación porque los del horario no están en {cfg['hojaCursos']}"
              f" ({len(con)}): {lista(con)}. Sus choques no se están contando.")
    if nada:
        t += f"\nEn {d['hoja']} sin paralelo en el horario ({len(nada)}): {lista(nada)}."
    return t


def _comparar_filtro(legacy_js, h, pred, cfg, replicas=3) -> tuple:
    cat = construir_catalogo(h, cfg)
    antes = copy.deepcopy((cfg, cat, pred))
    sin = demanda_sin_paralelo(pred, cat, cfg)
    js = legacy_js(f"""(function () {{ var c = {a_js(cfg)}, k = m.pfConstruirCatalogo_({a_js(h)}, c);
      var s = m.pfDemandaSinParalelo_({a_js(pred)}, k, c); return [s, m.pfTextoFiltroAsignaturas_(c, k, s, {replicas})]; }})()""")
    assert json_js(sin) == json_js(js[0])
    assert _texto_filtro(cfg, cat, sin, replicas) == js[1]
    assert (cfg, cat, pred) == antes
    return sin, js[1]


def test_demanda_de_runtests(legacy_js) -> None:
    h = pf_fixture()
    h[7][8] = "RESERVADA POR ADMINISTRACION PUBLI"
    cfg = _cfg(asignaturasSemestre=["ICI1111", "ICI2222", "ICI3333", "ICI9999"], hojaAsignaturasUsada="Asignaturas2027-1")
    pred = [["id", "a"], [1, "ICI1111, ICI9999"], [2, "ICI9999, ICI4444"], [3, "ICI2222"]]
    sin, texto = _comparar_filtro(legacy_js, h, pred, cfg)
    assert sin == [{"curso": "ICI9999", "pedidos": 2, "paralelosFuera": []}]
    assert "ICI4444" in texto and "RESERVADA POR ADMINISTRACION PUBLI" in texto

    cfg = _cfg(asignaturasSemestre=["ICI1111", "ICI2222", "ICI3333", "ICI4444"],
               paralelosCursos=["ICI1111-01", "ICI3333-01", "ICI4444-01"], hojaAsignaturasUsada="Asignaturas2027-1")
    sin, texto = _comparar_filtro(legacy_js, pf_fixture(), [["id", "a"], [1, "ICI2222, ICI1111"]], cfg)
    assert sin == [{"curso": "ICI2222", "pedidos": 1, "paralelosFuera": ["ICI2222-01", "ICI2222-02"]}]
    assert "ICI2222 [1,2]" in texto


def test_demanda_casos_borde(legacy_js) -> None:
    """Repetidas en la celda, filas vacías, claves numéricas (van primero en ``for…in``) y palabras de JS."""
    pred = [["id", "a"], [1, "ZZZ0001, ZZZ0001 , ,constructor"], None, [], [2, None], [3, "20, ZZZ0002"], [4, 20]]
    for semestre in (["ZZZ0002", "20", "ZZZ0001", "3", "ICI1111"], []):
        _comparar_filtro(legacy_js, pf_fixture(), pred, _cfg(asignaturasSemestre=semestre, hojaAsignaturasUsada="A"))
    h = pf_fixture()
    h[7][8], h[7][3] = "SIN-GUION-FINAL-", "RESERVA\n-X"
    _comparar_filtro(legacy_js, h, pred, _cfg(asignaturasSemestre=["ICI1111"], hojaAsignaturasUsada="A"))


@pytest.mark.parametrize("semilla", range(1, 7))
def test_demanda_y_filtro_inventados(legacy_js, semilla) -> None:
    h, pred, extra = grilla_diagnosticos(semilla)
    extra["asignaturasSemestre"] = extra["asignaturasSemestre"] + ["ZNO0000"]
    extra["paralelosCursos"] = extra["paralelosCursos"][3:]
    _comparar_filtro(legacy_js, h, pred, _cfg(**extra))


def test_demanda_en_v09_salta_la_sigla_invalida() -> None:
    cfg = _cfg(modoNormalizacion="v09", asignaturasSemestre=["ZZZ0001"])
    pred = [["id", "a"], [1, "FIN100-1401, ZZZ0001"]]
    assert demanda_sin_paralelo(pred, construir_catalogo(pf_fixture(), cfg), cfg) == [
        {"curso": "ZZZ0001", "pedidos": 1, "paralelosFuera": []}]


def test_demanda_encabezado_siglas_con_guion_y_orden(legacy_js) -> None:
    """Revisión 13b2: el encabezado no es un alumno; ``corregirSiglasConGuion``; los números de ``dudosos`` en orden."""
    pred = [["id", "ZZZ0001"], [1, "FIN100-14, ZZZ0001"]]
    for corregir in (False, True):
        cfg = _cfg(asignaturasSemestre=["ICI1111", "ZZZ0001", "FIN100-14"], corregirSiglasConGuion=corregir,
                   hojaAsignaturasUsada="A")
        sin, _ = _comparar_filtro(legacy_js, pf_fixture(), pred, cfg)
        assert {x["curso"]: x["pedidos"] for x in sin} == {"ZZZ0001": 1, "FIN100-14": int(corregir)}
    h = pf_fixture()
    h[2][3], h[3][3], h[4][3], h[5][3] = "ICI7777-3", "ICI7777-10", "ICI7777-2", "ICI7777-1"
    cfg = _cfg(asignaturasSemestre=["ICI7777", "ICI2222"], paralelosCursos=["ICI2222-02"], hojaAsignaturasUsada="A")
    _comparar_filtro(legacy_js, h, pred, cfg)
    (d,) = datos_filtro_asignaturas(cfg, construir_catalogo(h, cfg), [])["dudosos"]
    assert d == {"curso": "ICI7777", "numeros": ["1", "10", "2", "3"],
                 "paralelos": ["ICI7777-01", "ICI7777-02", "ICI7777-03", "ICI7777-10"]}


# --- ubicar_paralelo ---


@pytest.mark.parametrize("p", [
    {"paralelo": "ICI2222-02", "bloque": 7}, {"paralelo": "ICI2222-01"}, {"paralelo": "ICI2222-01", "bloque": 99},
    {"paralelo": "ICI1111-01", "fila": 3, "columna": 4, "bloque": 99}, {"paralelo": "ICI2222-02", "fila": 3, "columna": 4},
    {"paralelo": "ICI9999-01"}, {"paralelo": "ICI2222-02", "bloque": ""}, {"paralelo": "ICI2222-02", "bloque": "7"},
    {"paralelo": "ICI2222-02", "bloque": None}, {"paralelo": "ICI1111-01", "fila": "3", "columna": "4"},
    {"paralelo": "ICI1111-01", "fila": 300, "columna": 4}, {"paralelo": "ICI1111-01", "fila": 3, "columna": 400},
    {"paralelo": "ICI1111-01", "fila": 0, "columna": 4}, {"paralelo": "ICI1111-01", "fila": -2, "columna": 1.5},
])
def test_ubicar_como_node(legacy_js, p) -> None:
    js = legacy_js(f"m.pfUbicarParalelo_(m.pfFixture_(), m.pfConfigPorDefecto(), {a_js(p)})")
    assert json_js(ubicar_paralelo(pf_fixture(), config_por_defecto(), p)) == json_js(js)


@pytest.mark.parametrize("semilla", [3, 6])
def test_ubicar_inventados(legacy_js, semilla) -> None:
    """Con réplicas (``salasReplica``) y laboratorios en dos salas: cada paralelo en los 35 bloques."""
    h, _, extra = grilla_diagnosticos(semilla)
    cfg = _cfg(**extra)
    cat = construir_catalogo(h, cfg)
    ps = [{"paralelo": q, "bloque": b} for q in cat["paralelos"] for b in [None, *range(35)]]
    js = legacy_js(f"(function () {{ var H = {a_js(h)}, c = {a_js(cfg)}; return {a_js(ps)}.map(function (p) {{ "
                   "return m.pfUbicarParalelo_(H, c, p); }); })()")
    assert json_js([ubicar_paralelo(h, cfg, p) for p in ps]) == json_js(js)


def test_ubicar_no_mira_replicas_ni_toma_el_vacio_por_el_bloque_0(legacy_js) -> None:
    """Revisión 13b2. La réplica queda a la izquierda de la sala real; ``bloque: ""`` no es ``Number("")``."""
    h = pf_fixture()
    h[0][3], h[0][8] = "S2", "S1"
    h[2][3:8] = h[2][8:13] = ["ICI1111-1", "CATEDRA", "ANA", "S1", 30]
    h[6][8:13] = ["ICI3333-1", "CATEDRA", "CARLA", "S1", 30]  # primero en la grilla, Lu 9-10; luego Ma 1-2
    h[5][3:8] = ["ICI1111-1", "CATEDRA", "ANA", "S2", 30]
    h[2], h[5] = [*h[5][:3], *h[2][3:]], [*h[2][:3], *h[5][3:]]  # el bloque 0 va después
    cfg = _cfg(salasReplica={"S2": "S1"})
    ps = [{"paralelo": "ICI1111-01", **x} for x in ({}, {"bloque": ""}, {"bloque": 0}, {"bloque": 34})]
    js = legacy_js(f"""{a_js(ps)}.map(function (p) {{ var c = Object.assign(m.pfConfigPorDefecto(), {{salasReplica: {{"S2": "S1"}}}});
      return m.pfUbicarParalelo_({a_js(h)}, c, p); }})""")
    py = [ubicar_paralelo(h, cfg, p) for p in ps]
    assert json_js(py) == json_js(js)
    assert py[0] == py[1] == {"fila": 3, "columna": 9} and py[2] == {"fila": 6, "columna": 4}


def test_ubicar_en_v09() -> None:
    """El modo de la configuración; una celda inválida no es el paralelo."""
    h = pf_fixture()
    h[2][3], h[3][3] = "FIN100-14-7", "FIN100-1401"
    cfg = _cfg(modoNormalizacion="v09", siglasConGuion=["FIN100-14"])
    ahi = {"fila": 3, "columna": 4}
    for pedido in ({}, ahi, {"fila": 4, "columna": 4}):
        assert ubicar_paralelo(h, cfg, {"paralelo": "FIN100-14-07", **pedido}) == ahi
    h[4][3] = h[6][8] = "MAT1002-X"  # el antiguo lee MAT1002-0X; la celda indicada gana a la primera
    assert ubicar_paralelo(h, cfg, {"paralelo": "MAT1002-01", "fila": 7, "columna": 9}) == {"fila": 7, "columna": 9}


# --- armar_analisis ---


def _comparar_analisis(legacy_js, ctx, js_ctx, casos, replicas, busqueda_local, avisos=None) -> list:
    """``js_ctx`` define ``ctx`` en Node; las claves que suma la API se fijan igual en los dos lados."""
    bloques_foto = {p: list(b) for p, b in ctx["bloquesPorParalelo"].items()}
    movido = next(iter(bloques_foto))
    bloques_foto[movido] = [33]  # un paralelo que cambió desde la fotografía
    ctx = {**ctx, "estado": estado_desde_fotografia(ctx["fotografia"], ctx["bloquesPorParalelo"], ctx["config"]["ventanaIdeal"]),
           "replicas": replicas, "busquedaLocal": busqueda_local, "bloquesFoto": bloques_foto}
    if avisos is not None:
        ctx["avisosForma"] = avisos
    js = legacy_js(f"""(function () {{ {js_ctx}
      ctx.estado = m.pfEstadoDesdeFotografia_(ctx.fotografia, ctx.bloquesPorParalelo, ctx.config.ventanaIdeal);
      ctx.replicas = {replicas}; ctx.busquedaLocal = {a_js(busqueda_local)}; ctx.bloquesFoto = {a_js(bloques_foto)};
      var av = {a_js(avisos)}; if (av) ctx.avisosForma = av;
      return {a_js(casos)}.map(function (c) {{ return m.pfArmarAnalisis_(ctx, c[0], c[1], c[2]); }}); }})()""")
    antes = copy.deepcopy(ctx)
    py = [armar_analisis(ctx, *c) for c in casos]
    for c, a, b in zip(casos, py, js, strict=True):
        assert json_js(a) == json_js(b), c
    assert ctx == antes
    return py


def _casos(bpp, opciones) -> list:
    return [[q, b, o] for q, bs in bpp.items() for b in bs for o in opciones]


def test_analisis_escenario_b(legacy_js) -> None:
    h, pred, extra = escenario_b()
    e = escenario_py(h, pred, extra)
    casos = _casos(e["ctx"]["bloquesPorParalelo"], [None, {"reubicar": True}, {"profesorSupuesto": "BETO"}])
    casos += [["CCC3003-01", 24, {}], ["ZZZ0000-01", 0, {}]]  # clave protegida; un paralelo que no está
    js_ctx = escenario_js(h, pred, extra)
    py = _comparar_analisis(legacy_js, e["ctx"], js_ctx, casos, 1, True, ["Aviso de forma."])
    assert py[-2]["advertencias"][:2] == ["Aviso de forma.", "Ju 7 - 8 es clave protegida de la Escuela: "
                                          "no deberían programarse clases aquí."]
    servicio = next(a for a in py if a["externo"])
    assert servicio["paralelo"] == "MAT1000-XX" and servicio["sugerencias"] == [] and servicio["reparto"] is None


def test_analisis_sin_profesor_y_con_supuesto(legacy_js) -> None:
    """Los asertos de runTestsPF: el supuesto que no puede, y el que no tiene sigla."""
    h = pf_fixture()
    h[2][5] = ""  # ICI1111-01 sin profesor
    pred = [["id", "a"], [1, "ICI1111, ICI2222"], [2, "ICI2222, ICI3333"], [3, "ICI1111"]]
    e = escenario_py(h, pred, {})
    casos = [["ICI1111-01", 0, o] for o in ({"profesorSupuesto": "CARLA"}, {"profesorSupuesto": "PEDRO SIN SIGLA"}, None)]
    a, b, c = _comparar_analisis(legacy_js, e["ctx"], escenario_js(h, pred, {}), casos, 2, False)
    assert any(t.startswith("CARLA no está disponible en Lu 1 - 2") for t in a["advertencias"])
    assert a["profesorSupuesto"] == "CARLA" and a["profesoresPorActividad"] is None
    assert "se considera disponible en todos los bloques" in b["notaProfesor"]
    assert c["sinProfesor"] is True and any("no tiene profesor asignado" in t for t in c["advertencias"])


def test_analisis_sin_recursos(legacy_js) -> None:
    h, pred, extra = escenario_b()
    ctx = {**escenario_py(h, pred, extra)["ctx"], "recursos": None}
    js_ctx = escenario_js(h, pred, extra) + " ctx.recursos = null;"
    _comparar_analisis(legacy_js, ctx, js_ctx, _casos(ctx["bloquesPorParalelo"], [None]), 1, True)


@pytest.mark.parametrize("semilla", [1, 2, 3])
def test_analisis_inventados(legacy_js, semilla) -> None:
    h, pred, extra = grilla_diagnosticos(semilla, alumnos=40)
    e = escenario_diag_py(h, pred, extra)
    # ``escenario_diag_js`` usa globales del navegador: aquí se declaran y no hace falta ``armarSalas``.
    js_ctx = ("var cfg, grilla, catalogo, recursos, ctx; function armarSalas() {} " + escenario_diag_js(h, pred, extra))
    casos = _casos(e["ctx"]["bloquesPorParalelo"], [{"reubicar": semilla == 2, "profesorSupuesto": "FELI"}])
    _comparar_analisis(legacy_js, e["ctx"], js_ctx, casos, 3, semilla != 3)


def test_analisis_taller_y_laboratorio(legacy_js) -> None:
    h, pred = grilla_inventada(5, alumnos=50)
    extra = {"semilla": 5, "ventanaIdeal": 4}
    e = escenario_py(h, pred, extra)
    _comparar_analisis(legacy_js, e["ctx"], escenario_js(h, pred, extra),
                       _casos(e["ctx"]["bloquesPorParalelo"], [None]), 1, True)


# --- Revisión de la 13b2: ramas del análisis que ninguna prueba distinguía ---


def test_analisis_supuesto_con_taller(legacy_js) -> None:
    """«CARLA, ANA» supuesto en una clase TALLER es ANA; en la cátedra, CARLA."""
    h = pf_fixture()
    h[2][5] = ""
    h[6][3:8] = ["ICI1111-1", "TALLER", "", "S1", 30]  # Ma 1-2: solo puede BETO
    pred = [["id", "a"], [1, "ICI1111, ICI2222"], [2, "ICI1111"]]
    e = escenario_py(h, pred, {})
    casos = [["ICI1111-01", b, {"profesorSupuesto": "CARLA, ANA"}] for b in (0, 7)]
    catedra, taller = _comparar_analisis(legacy_js, e["ctx"], escenario_js(h, pred, {}), casos, 1, True)
    no_puede = [[t.split(" no está")[0] for t in a["advertencias"] if "donde está hoy" in t] for a in (catedra, taller)]
    assert no_puede == [["CARLA"], ["ANA"]] and taller["conTaller"] is True


def test_analisis_servicio_protegido_y_profesores_sin_sigla(legacy_js) -> None:
    h, pred, extra = escenario_b()
    h[26][3:8] = ["MAT1000-XX", "CATEDRA", "", "S1", 20]  # Ju 7-8, clave protegida
    h[3][15] = h[30][15] = "FELI, GINA"
    e = escenario_py(h, pred, extra)
    servicio, dos = _comparar_analisis(legacy_js, e["ctx"], escenario_js(h, pred, extra),
                                       [["MAT1000-XX", 24, None], ["CCC3003-01", 1, None]], 1, True)
    assert not any("clave protegida" in t for t in servicio["advertencias"])
    assert dos["notaProfesor"].startswith("FELI, GINA no tienen sigla")


def test_analisis_sin_columnas_de_disponibilidad(legacy_js) -> None:
    """No se sabe si el profesor puede: ni se dice que no, ni se comenta la sigla."""
    h = [f[:13] for f in pf_fixture()]
    pred = [["id", "a"], [1, "ICI1111, ICI2222"]]
    e = escenario_py(h, pred, {})
    (a,) = _comparar_analisis(legacy_js, e["ctx"], escenario_js(h, pred, {}), [["ICI1111-01", 0, None]], 1, True)
    assert a["advertencias"] == ["No encontré las columnas de disponibilidad: no se validó si el profesor puede venir."]
    assert a["notaProfesor"] == ""


def test_analisis_limita_las_distribuciones(legacy_js) -> None:
    """12 valores de ventanas y 6 de choques, aunque haya más."""
    h, pred = grilla_inventada(2, salas=6, asignaturas=0, alumnos=0, externo=False)
    siglas = []
    for b in (0, 2, 5, 7, 10, 13, 15):  # 6 asignaturas de un paralelo en cada uno de estos bloques
        for s in range(6):
            siglas.append(f"ZZZ{b:02}0{s}")
            h[2 + b][3 + 5 * s:8 + 5 * s] = [siglas[-1] + "-1", "CATEDRA", "ANA", f"S{s + 1}", 20]
    pred += [[i + 1, ", ".join(siglas[(i * 5 + j * (i % 7 + 1)) % 42] for j in range(i % 13 + 1))] for i in range(150)]
    e = escenario_py(h, pred, {"semilla": 2})
    ctx = e["ctx"]
    estado = estado_desde_fotografia(ctx["fotografia"], ctx["bloquesPorParalelo"], ctx["config"]["ventanaIdeal"])
    assert len(estado["histVentanaCruda"]) > 12 and len(estado["histChoques"]) > 6
    (a,) = _comparar_analisis(legacy_js, ctx, escenario_js(h, pred, {"semilla": 2}),
                              [[next(iter(ctx["bloquesPorParalelo"])), 0, None]], 1, True)
    assert (len(a["distribucionVentanas"]), len(a["distribucionChoques"])) == (12, 6)


def test_analisis_sin_los_bloques_de_la_fotografia() -> None:
    """Sin ``bloquesFoto`` no se sabe cuántos cambiaron: ``None``, no 0."""
    h, pred, extra = escenario_b()
    ctx = escenario_py(h, pred, extra)["ctx"]
    ctx = {**ctx, "estado": estado_desde_fotografia(ctx["fotografia"], ctx["bloquesPorParalelo"], ctx["config"]["ventanaIdeal"]),
           "replicas": 1, "busquedaLocal": True}
    assert armar_analisis(ctx, "CCC3003-01", 1)["cambiosDesdeFoto"] is None
