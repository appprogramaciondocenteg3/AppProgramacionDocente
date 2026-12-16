"""Cambios (Sesión 11): aplicar y deshacer, consistencia entre las dos formas de mover, H2 y la parte D (V-07).

Datos inventados: ``pf_fixture()`` (``pfFixture_``) con la matrícula de runTestsPF y las
grillas de ``apoyo_movimientos``.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest

from apoyo import a_js, json_js, pf_fixture
from apoyo_movimientos import grilla_inventada
from motor.azar import mulberry32
from motor.cambios import (agregar_clase, agregar_disponibilidad, aplicar_cambio, contexto_de_trabajo, deshacer,
                           estudiantes_de_celda, fila_de_bloque, mover_clase, nombres_salas, resumen_de_trabajo,
                           salas_libres, simulacion_completa, trabajo_inicial, validar_mover)
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.movimientos import aplicar_movimiento
from motor.recursos import conflictos

MATRICULA = [["rut", "asignaturas"], [1, "ICI1111, ICI2222"], [2, "ICI1111, ICI3333"],
             [3, "ICI2222, ICI4444"], [4, "ICI1111, ICI2222, ICI3333, ICI4444"]]  # pfMatriculaFixture_


def _cfg(**extra: Any) -> dict[str, Any]:
    cfg = config_por_defecto()
    cfg.update(extra)
    return cfg


def _mover_al_azar(t: dict[str, Any], cfg: dict[str, Any], p: list[list[Any]], rnd: Any) -> dict[str, Any]:
    ctx = contexto_de_trabajo(t, cfg)
    entradas = [e for e in ctx["catalogo"]["entradas"] if not e["replica"]]
    while True:
        e = entradas[int(rnd() * len(entradas))]
        destino = int(rnd() * 35)
        if destino in ctx["catalogo"]["bloquesPorParalelo"][e["paralelo"]]:
            continue
        g = t["grilla"]
        libres = salas_libres(g, fila_de_bloque(g, destino), e["columna"], estudiantes_de_celda(g[e["fila"]], e["columna"]),
                              cfg)
        if libres:
            return mover_clase(t, cfg, p, e, e["paralelo"], e["bloque"], destino, libres[0]["columna"],
                               libres[0]["nombre"], nombres_salas(t["grilla"]))


# --- aplicar y deshacer ---


@pytest.mark.parametrize("semilla", [1, 7, 21])
def test_aplicar_y_deshacer_vuelve_al_trabajo_anterior(semilla):
    h, p = grilla_inventada(semilla)
    cfg = _cfg(semilla=semilla, ventanaIdeal=4)
    t0 = trabajo_inicial(h, p, cfg, 2, True)
    rnd = mulberry32(semilla)
    pasos = [t0]
    for _ in range(3):
        copia = copy.deepcopy(pasos[-1])
        siguiente = _mover_al_azar(pasos[-1], cfg, p, rnd)
        assert json_js(pasos[-1]) == json_js(copia)  # no muta lo que recibe
        pasos.append(siguiente)
    t = pasos[-1]
    for anterior in reversed(pasos[:-1]):
        t = deshacer(t)
        # exactamente el anterior, con el orden de las claves (la entrada de deshacer ya no está)
        assert json_js(t) == json_js(anterior)
    assert json_js(deshacer(t)) == json_js(t0)  # pila vacía: no hace nada


def test_aplicar_cambio_no_muta():
    t = {"grilla": [[1]], "fotografia": [], "estado": {}, "bloquesFoto": {}, "replicas": 1, "busquedaLocal": True,
         "pendientes": [{"tipo": "a3"}], "pila": [{"celdas": [], "estado": {}}]}
    antes = json_js(t)
    n = aplicar_cambio(t, [{"tipo": "x"}], {"nPendientes": 0, "celdas": []}, estado={"a": 1})
    assert json_js(t) == antes
    assert [c["tipo"] for c in n["pendientes"]] == ["a3", "x"] and len(n["pila"]) == 2 and n["estado"] == {"a": 1}
    assert deshacer(n)["pendientes"] == [{"tipo": "a3"}, {"tipo": "x"}]  # nPendientes 0 no quita nada
    sin_n = deshacer(aplicar_cambio(t, [{"tipo": "x"}], {"celdas": []}))  # undefined → quita 1
    assert sin_n["pendientes"] == [{"tipo": "a3"}] and sin_n["estado"] is None  # ctx.estado = u.estado (undefined)


def test_deshacer_alarga_una_fila_corta(legacy_cliente):
    """[OBS] Con una fila más corta que la sala, aplicar y deshacer no la deja igual: la
    restauración escribe 5 valores y los que faltaban vuelven como huecos (``null``)."""
    fx = pf_fixture()
    fx[7] = fx[7][:9]  # Mi 1-2 termina en la celda Curso de S2
    cfg = _cfg()
    t = trabajo_inicial(fx, MATRICULA, cfg, 1, True)
    e = {"fila": 2, "columna": 3}
    d = deshacer(mover_clase(t, cfg, MATRICULA, e, "ICI1111-01", 0, 14, 9, "S2", nombres_salas(fx)))
    assert d["grilla"][7] == fx[7] + [None, None, None, None]
    js = legacy_cliente(
        f"cfg = m.pfConfigPorDefecto(); grilla = H.map(function (f) {{ return f.slice(); }}); "
        "catalogo = m.pfConstruirCatalogo_(grilla, cfg); recursos = m.pfRecursos_(grilla, catalogo, cfg.horasMallas); "
        "armarSalas(); __PREDICCION = P; generarFotografia(1, true, false, ''); "
        f"mov = {{ paralelo: 'ICI1111-01', entrada: {a_js(e)}, idBloque: 0, destino: 14, sala: {{ columna: 9 }} }}; "
        "aplicarMovimiento(); deshacerUltimo(); grilla[7]", H=fx, P=MATRICULA)
    assert json_js(d["grilla"][7]) == json_js(js)


# --- consistencia: las dos formas de mover (A8) ---


@pytest.mark.parametrize("semilla", [2, 5, 12])
def test_repartir_de_nuevo_es_la_simulacion_completa(semilla):
    """Tras un cambio, el trabajo (repartido de nuevo) es la simulación completa de su grilla."""
    h, p = grilla_inventada(semilla)
    cfg = _cfg(semilla=semilla, ventanaIdeal=4)
    t = trabajo_inicial(h, p, cfg, 2, semilla % 2 == 0)
    rnd = mulberry32(semilla)
    for _ in range(3):
        t = _mover_al_azar(t, cfg, p, rnd)
        s = simulacion_completa(t["grilla"], p, cfg, t["busquedaLocal"], t["replicas"])
        assert json_js([s["fotografia"], s["estado"], s["resumen"]]) == \
            json_js([t["fotografia"], t["estado"], resumen_de_trabajo(t, contexto_de_trabajo(t, cfg))])


@pytest.mark.parametrize("semilla", [3, 9])
def test_solo_afectados_y_repartir_dan_los_mismos_bloques(semilla):
    """``aplicar_movimiento`` (solo a los afectados, sin y con reubicar) y repartir de nuevo dan
    los mismos bloques por paralelo, con los ids en el mismo orden (el incremental los ordena,
    como el catálogo). [OBS] El orden de las **claves** puede diferir: el catálogo rearmado
    lee los paralelos en el orden nuevo de la grilla y el incremental conserva el de antes
    (se comprueba que pasa en estos datos). No cambia ninguna cifra.

    [OBS] Excepción, el laboratorio dividido (el mismo paralelo en dos salas del bloque de
    origen): mover una de las dos clases deja la otra en el origen, pero el incremental quita
    el bloque entero (``pfBloquesConMovimiento_`` quita todas las copias). Las dos formas de A8
    no coinciden ahí; se reproduce y queda como pregunta en specs/cambios."""
    h, p = grilla_inventada(semilla)
    cfg = _cfg(semilla=semilla, ventanaIdeal=4)
    t = trabajo_inicial(h, p, cfg, 1, True)
    ctx = contexto_de_trabajo(t, cfg)
    propias = [x for x in ctx["catalogo"]["entradas"] if not x["replica"]]
    vistos = otro_orden = divididos = 0
    for e in propias[:14]:
        dividido = sum(x["paralelo"] == e["paralelo"] and x["bloque"] == e["bloque"] for x in propias) > 1
        g = t["grilla"]
        for destino in range(35):
            if destino in ctx["catalogo"]["bloquesPorParalelo"][e["paralelo"]]:
                continue
            libres = salas_libres(g, fila_de_bloque(g, destino), e["columna"], None, cfg)
            if not libres:
                continue
            nuevo = mover_clase(t, cfg, p, e, e["paralelo"], e["bloque"], destino, libres[0]["columna"])
            completo = construir_catalogo(nuevo["grilla"], cfg)["bloquesPorParalelo"]
            for r in (False, True):
                inc = aplicar_movimiento(t["estado"], ctx, e["paralelo"], e["bloque"], destino, {"reubicar": r})
                if dividido:
                    assert e["bloque"] in completo[e["paralelo"]]
                    assert inc["bloquesPorParalelo"][e["paralelo"]] == \
                        [b for b in completo[e["paralelo"]] if b != e["bloque"]]
                    divididos += 1
                    continue
                assert inc["bloquesPorParalelo"] == completo  # == de dict: sin mirar el orden de las claves
                otro_orden += json_js(inc["bloquesPorParalelo"]) != json_js(completo)
            assert json_js(nuevo["bloquesFoto"]) == json_js(completo)
            vistos += 1
            if destino > 20:
                break
    assert vistos > 50 and otro_orden > 0
    if semilla == 3:
        assert divididos > 0  # en esta grilla hay un laboratorio dividido


# --- H2 (aviso 2): mover o agregar no deja bloques repetidos ---


def test_h2_bloques_repetidos_inalcanzables():
    fx = pf_fixture()
    cfg = _cfg()
    t = trabajo_inicial(fx, MATRICULA, cfg, 1, True)
    # laboratorio dividido: la misma clase en S2 del mismo bloque (Lu 1-2) que ya tiene en S1
    t = agregar_clase(t, cfg, MATRICULA, "ICI1111-1", "LABORATORIO", 0, 9, True, "S2")
    t = mover_clase(t, cfg, MATRICULA, {"fila": 3, "columna": 3}, "ICI2222-01", 1, 0, None)  # sin sala: nada
    bpp = construir_catalogo(t["grilla"], cfg)["bloquesPorParalelo"]
    assert bpp["ICI1111-01"] == [0]
    assert all(len(v) == len(set(v)) for v in bpp.values())
    assert all(len(v) == len(set(v)) for v in t["bloquesFoto"].values())


# --- parte D: lo confirmado de V-07 ---


def _p(**k: Any) -> dict[str, Any]:
    base = {"paralelo": "ICI1111-01", "fila": 3, "columna": 4, "destino": 34, "columnaDestino": 9}
    base.update(k)
    return base


def test_validar_mover_validaciones_duras():
    fx = pf_fixture()
    fx2 = pf_fixture()
    fx2[7][3:5] = ["ICI1111-1", "CATEDRA"]  # ICI1111-01 también en Mi 1-2 (S1)
    cfg = _cfg()
    cfg_r = _cfg(salasReplica={"S2": "S1"})
    assert validar_mover(fx, cfg, None, _p(paralelo="ICI9999-01")) == \
        {"error": "La hoja cambió desde el análisis: vuelve a seleccionar ICI9999-01."}
    assert validar_mover(fx, cfg, None, _p(columna=5)) == {"error": "Esa columna no es de una sala."}
    assert validar_mover(fx, cfg, None, _p(destino=20)) == {"error": "No encontré el bloque de destino en la hoja."}
    assert validar_mover(fx, cfg, None, _p(columnaDestino=5)) == {"error": "La sala de destino no es válida."}
    assert validar_mover(fx, cfg_r, None, _p()) == {"error": "Esa sala es una réplica de otra: elige una sala de verdad."}
    assert validar_mover(fx, cfg, None, _p(columnaDestino=4)) == \
        {"error": "Esa sala se ocupó en Vi 13 - 14 mientras elegías. Elige otra."}
    assert validar_mover(fx2, cfg, None, _p(destino=14)) == {"error": "ICI1111-01 ya tiene clases en Mi 1 - 2."}
    solo_sala = validar_mover(fx, cfg, None, _p(destino=0))
    assert solo_sala["soloSala"] is True and solo_sala["avisos"] == []
    ok = validar_mover(fx, cfg, None, _p())
    assert {k: ok[k] for k in ("fila", "columna", "desde", "destino", "filaDestino", "columnaDestino")} == \
        {"fila": 2, "columna": 3, "desde": 0, "destino": 34, "filaDestino": 5, "columnaDestino": 8}
    with pytest.raises(ValueError):
        validar_mover(fx, cfg, None, _p(), modo="otro")


def test_validar_mover_v07_bloquea_dos_clases_a_la_vez():
    fx = pf_fixture()
    cfg = _cfg(bloquesProtegidos=["Vi 13 - 14", "Ma 1 - 2"])
    t = trabajo_inicial(fx, MATRICULA, cfg, 1, True)
    rec = contexto_de_trabajo(t, cfg)["recursos"]
    antiguo = validar_mover(fx, cfg, rec, _p())  # ANA ya hace ICI4444-01 en Vi 13-14
    assert [a["codigo"] for a in antiguo["avisos"]] == ["ocupado", "clave_protegida"]
    assert [a["texto"] for a in antiguo["avisos"]][:1] == conflictos(rec, "ICI1111-01", 0, 34)
    assert all(a["aceptable"] for a in antiguo["avisos"])
    assert validar_mover(fx, cfg, rec, _p(), modo="v07") == \
        {"error": "ANA ya hace clases ahí (ICI4444-01)", "codigo": "ocupado"}
    # «no disponible» no bloquea en ningún modo; la clave protegida bloquea en "v07" (Sesión RC2)
    r = validar_mover(fx, cfg, rec, _p(destino=7, columnaDestino=4))
    assert [(a["codigo"], a.get("sigla")) for a in r["avisos"]] == [("no_disponible", "A"), ("clave_protegida", None)]
    assert validar_mover(fx, cfg, rec, _p(destino=7, columnaDestino=4), modo="v07") == \
        {"error": "Ma 1 - 2 es clave protegida de la Escuela", "codigo": "clave_protegida"}


def test_agregar_disponibilidad_como_cambio():
    fx = pf_fixture()
    cfg = _cfg()
    t = trabajo_inicial(fx, MATRICULA, cfg, 1, True)
    p = _p(destino=7, columnaDestino=4)  # Ma 1-2: solo B disponible
    aviso = validar_mover(fx, cfg, contexto_de_trabajo(t, cfg)["recursos"], p, modo="v07")["avisos"][0]
    assert aviso["codigo"] == "no_disponible" and aviso["texto"] == "ANA no está disponible en ese bloque"
    t2 = agregar_disponibilidad(t, aviso["sigla"], 7)
    assert t2["grilla"][6][13] == "B, A"  # la columna donde ya aparece la sigla («Disponibilidad»)
    assert t2["pendientes"] == [{"tipo": "disponibilidad", "sigla": "A", "bloque": 7, "texto": "A disponible en Ma 1 - 2"}]
    assert validar_mover(t2["grilla"], cfg, contexto_de_trabajo(t2, cfg)["recursos"], p, modo="v07")["avisos"] == []
    assert json_js(agregar_disponibilidad(t2, "a", 7)) == json_js(t2)  # ya está: nada
    assert json_js(deshacer(t2)) == json_js(t)
    # la disponibilidad como última columna: deshacer no alarga la fila (guarda las 5 celdas que terminan en ella)
    corta = [f[:14] for f in fx]
    tc = trabajo_inicial(corta, MATRICULA, cfg, 1, True)
    assert json_js(deshacer(agregar_disponibilidad(tc, "A", 7))) == json_js(tc)
    sin_columnas = [f[:13] for f in fx]
    with pytest.raises(ValueError):
        agregar_disponibilidad(dict(t, grilla=sin_columnas), "A", 7)


def test_deshacer_restaura_las_celdas_en_orden_inverso():
    """[OBS] ``u.celdas.slice().reverse()``: si dos celdas se pisan, gana la primera de la lista."""
    g = [["Día", "", "Bloque", "a", "b", "c", "d", "e", "f", "g"]]
    t = {"grilla": g, "fotografia": [], "estado": None, "bloquesFoto": None, "pendientes": [{"x": 1}],
         "pila": [{"celdas": [{"fila": 0, "columna": 3, "valores": [1, 2, 3, 4, 5]},
                              {"fila": 0, "columna": 5, "valores": [6, 7, 8, 9, 10]}]}]}
    d = deshacer(t)
    assert d["grilla"] == [["Día", "", "Bloque", 1, 2, 3, 4, 5, 9, 10]]
    assert d["pendientes"] == [] and d["pila"] == [] and t["grilla"] is g and g[0][3] == "a"


def test_destino_sin_salas_libres_da_none():
    """Criterio del SPEC: sin salas libres en el destino (y sin sala elegida), ``simular_destino``,
    ``grilla_con_clase`` y ``simular_agregar`` devuelven ``None``, como en el navegador."""
    from motor.cambios import grilla_con_clase, simular_agregar, simular_completo, simular_destino
    fx, cfg = pf_fixture(), _cfg()
    fd = fila_de_bloque(fx, 14)
    libres = salas_libres(fx, fd, -1, None, cfg)
    assert libres
    llena = [list(f) for f in fx]
    for s in libres:
        llena[fd][s["columna"] - 1] = "ZZZ9999-01"
    assert salas_libres(llena, fd, -1, None, cfg) == []
    e = next(x for x in construir_catalogo(llena, cfg)["entradas"] if x["bloque"] != 14 and not x["replica"])
    antes = simular_completo(llena, MATRICULA, cfg, True, 1)
    entrada = {"fila": e["fila"], "columna": e["columna"]}
    assert simular_destino(llena, entrada, e["paralelo"], 14, MATRICULA, cfg, True, 1, antes=antes) is None
    assert grilla_con_clase(llena, 14, "ICI1111-9", "CATEDRA", cfg) is None
    assert simular_agregar(llena, 14, "ICI1111-9", "CATEDRA", MATRICULA, cfg, True, 1, antes=antes) is None
    # con la sala elegida sí simula, aunque esté ocupada (la valida `validar_mover`, no la simulación)
    assert simular_destino(llena, entrada, e["paralelo"], 14, MATRICULA, cfg, True, 1, libres[0]["columna"],
                           antes=antes) is not None
