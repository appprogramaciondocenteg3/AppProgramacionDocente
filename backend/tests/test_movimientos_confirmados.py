"""Sesión RC2 (specs/movimientos-confirmados): el modo ``"v07"`` de los movimientos.

Los valores esperados son los «Casos calculados a mano» del SPEC, sobre el escenario B. El modo
antiguo (G-09, G-10, G-11) lo revisan ``test_movimientos*.py`` y ``test_cambios*.py``.
"""

from __future__ import annotations

import copy
from collections import Counter
from typing import Any

import pytest

from apoyo import json_js
from apoyo_escenario import leer_b
from apoyo_movimientos import grilla_inventada
from motor.cambios import (MovimientoBloqueado, aplicar_cambio_sala, contexto_de_trabajo, deshacer, eliminar_clase,
                           mover_clase, mover_en_grilla, mover_juntas, nombres_salas, resumen_de_trabajo,
                           salas_libres, simular_destino, trabajo_inicial, validar_mover, validar_simulacion)
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.movimientos import (aplicar_movimiento, bloques_con_movimiento, conflictos_detallados,
                               resumen_tras_movimiento, sugerencias, sugerencias_detalladas)

S1, S2, S3 = 3, 8, 13  # columna (desde 0) de cada sala
MI_5, JU_5, JU_7, MI_13 = 16, 23, 24, 20
PROTEGIDA = "Ju 7 - 8 es clave protegida de la Escuela"
EXCEPCION = {"autorizadoPor": "coordinacion", "fecha": "2026-12-16T10:30:00-03:00", "motivo": "Única sala"}
CIFRAS = ("alumnosConChoque", "choques", "ventanasPorAlumno", "desbalance")


def _cfg(**cambios: Any) -> dict[str, Any]:
    return {**config_por_defecto(), "semilla": 12345, "ventanaIdeal": 4, **cambios}


def _trabajo(h: list[list[Any]] | None = None, cfg: dict[str, Any] | None = None):
    cfg = cfg or _cfg()
    t = trabajo_inicial(h or leer_b("horario.json"), leer_b("prediccion.json"), cfg, 1, True)
    return t, cfg, contexto_de_trabajo(t, cfg)


def _con_laboratorio() -> list[list[Any]]:
    """Caso D: DDD4004-1 en S2 (ANA) y S3 (BETO) de Mi 5-6 (fila 18)."""
    h = leer_b("horario.json")
    h[18][S2 + 1] = "LABORATORIO"
    h[18][S3:S3 + 5] = ["DDD4004-1", "LABORATORIO", "BETO", "S3", 20]
    return h


def _p(paralelo: str, fila: int, columna: int, destino: int, sala: int) -> dict[str, Any]:
    return {"paralelo": paralelo, "fila": fila + 1, "columna": columna + 1, "destino": destino,
            "columnaDestino": sala + 1}


def _mover(t, cfg, paralelo, fila, columna, desde, destino, sala, **mas):
    return mover_clase(t, cfg, leer_b("prediccion.json"), {"fila": fila, "columna": columna}, paralelo, desde,
                       destino, sala + 1, nombres_sala=nombres_salas(t["grilla"]), **mas)


def _cifras(r):
    return tuple(r[k] for k in CIFRAS)


CCC = _p("CCC3003-01", 3, S3, JU_7, S3)
LAB = _p("DDD4004-01", 18, S2, MI_13, S3)


# --- A. Clave protegida ---


def test_a_la_clave_protegida_bloquea_sin_excepcion():
    t, cfg, ctx = _trabajo()
    antes = json_js(t)
    assert validar_mover(t["grilla"], cfg, ctx["recursos"], CCC, "v07") == \
        {"error": PROTEGIDA, "codigo": "clave_protegida"}
    with pytest.raises(MovimientoBloqueado, match=PROTEGIDA) as e:
        _mover(t, cfg, "CCC3003-01", 3, S3, 1, JU_7, S3, modo="v07")
    assert e.value.codigo == "clave_protegida" and json_js(t) == antes


def test_a_con_excepcion_se_mueve_queda_registrada_y_se_deshace():
    t, cfg, ctx = _trabajo()
    antes = json_js(t)
    registro = {"regla": "clave_protegida", "bloque": JU_7, "texto": PROTEGIDA, **EXCEPCION}
    v = validar_mover(t["grilla"], cfg, ctx["recursos"], CCC, "v07", EXCEPCION)
    assert v["excepcion"] == registro
    assert [(a["codigo"], a["aceptable"]) for a in v["avisos"]] == [("no_disponible", True)]

    t2 = _mover(t, cfg, "CCC3003-01", 3, S3, 1, JU_7, S3, modo="v07", excepcion=EXCEPCION)
    (cambio,) = t2["pendientes"]
    assert cambio["excepcion"] == registro and cambio["texto"] == "CCC3003-01: Lu 3 - 4 → Ju 7 - 8 (S3)"
    assert contexto_de_trabajo(t2, cfg)["bloquesPorParalelo"]["CCC3003-01"] == [JU_7, 28]
    assert json_js(deshacer(t2)) == antes == json_js(t)


def test_a_cifras_de_los_afectados():
    t, _, ctx = _trabajo()
    r = resumen_tras_movimiento(ctx, "CCC3003-01", 1, JU_7, False)["resumen"]
    assert (r["alumnosConChoque"], r["ventanasPorAlumno"]) == (0, 4 / 9)


def test_el_motivo_es_opcional_y_quien_y_cuando_no():
    t, cfg, ctx = _trabajo()
    sin_motivo = {k: v for k, v in EXCEPCION.items() if k != "motivo"}
    assert validar_mover(t["grilla"], cfg, ctx["recursos"], CCC, "v07", sin_motivo)["excepcion"]["motivo"] == ""
    for falta in ("autorizadoPor", "fecha"):
        for valor in (None, "", "  "):
            with pytest.raises(ValueError, match="quién la autorizó y cuándo"):
                validar_mover(t["grilla"], cfg, ctx["recursos"], CCC, "v07", {**EXCEPCION, falta: valor})
    with pytest.raises(ValueError, match="v07"):
        validar_mover(t["grilla"], cfg, ctx["recursos"], CCC, excepcion=EXCEPCION)
    with pytest.raises(ValueError, match="v07"):
        _mover(t, cfg, "CCC3003-01", 3, S3, 1, JU_7, S3, excepcion=EXCEPCION)


@pytest.mark.parametrize("mala", [
    {}, [], "coordinacion", True, False, 0,
    {**EXCEPCION, "autorizadoPor": False}, {**EXCEPCION, "autorizadoPor": True}, {**EXCEPCION, "autorizadoPor": 0},
    {**EXCEPCION, "autorizadoPor": {"rol": "x"}}, {**EXCEPCION, "fecha": 1}, {**EXCEPCION, "fecha": float("nan")},
    {**EXCEPCION, "motivo": False}, {**EXCEPCION, "motivo": ["x"]}])
def test_una_excepcion_mal_formada_no_levanta_el_bloqueo(mala):
    """Revisión RC2, H1: ``autorizadoPor: False`` levantaba la clave protegida y quedaba como «false»."""
    t, cfg, ctx = _trabajo()
    with pytest.raises(ValueError, match="excepción") as e:
        validar_mover(t["grilla"], cfg, ctx["recursos"], CCC, "v07", mala)
    assert not isinstance(e.value, MovimientoBloqueado)
    with pytest.raises(ValueError, match="excepción"):
        _mover(t, cfg, "CCC3003-01", 3, S3, 1, JU_7, S3, modo="v07", excepcion=mala)


def test_una_excepcion_que_no_hace_falta_no_se_registra():
    t, cfg, _ = _trabajo()
    t2 = _mover(t, cfg, "CCC3003-01", 3, S3, 1, 9, S3, modo="v07", excepcion=EXCEPCION)
    assert "excepcion" not in t2["pendientes"][0]
    assert json_js(t2) == json_js(_mover(t, cfg, "CCC3003-01", 3, S3, 1, 9, S3))  # una sola sala: como el antiguo


# --- B. Dos clases a la vez ---


@pytest.mark.parametrize("protegidos", [["Ju 7 - 8"], ["Mi 5 - 6"]])
@pytest.mark.parametrize("excepcion", [None, EXCEPCION])
def test_b_dos_clases_a_la_vez_bloquea_siempre(protegidos, excepcion):
    t, cfg, ctx = _trabajo(cfg=_cfg(bloquesProtegidos=protegidos))
    esperado = {"error": "ANA ya hace clases ahí (DDD4004-01)", "codigo": "ocupado"}
    assert validar_mover(t["grilla"], cfg, ctx["recursos"], _p("AAA1001-01", 2, S1, MI_5, S3), "v07",
                         excepcion) == esperado
    with pytest.raises(MovimientoBloqueado) as e:
        _mover(t, cfg, "AAA1001-01", 2, S1, 0, MI_5, S3, modo="v07", excepcion=excepcion)
    assert e.value.codigo == "ocupado"


def test_las_validaciones_de_r_mov_10_siguen():
    t, cfg, _ = _trabajo()
    with pytest.raises(MovimientoBloqueado, match="ya tiene clases en Vi 1 - 2") as e:
        _mover(t, cfg, "CCC3003-01", 3, S3, 1, 28, S1, modo="v07")
    assert e.value.codigo is None
    with pytest.raises(ValueError, match="modo desconocido"):
        _mover(t, cfg, "CCC3003-01", 3, S3, 1, 9, S3, modo="otro")


# --- C. Bloqueados al final ---


def test_c_los_bloqueados_van_al_final():
    t, _, ctx = _trabajo()
    antiguo = [s["idHasta"] for s in sugerencias(t["estado"], ctx, "CCC3003-01", 1, 35)]
    nuevo = sugerencias_detalladas(t["estado"], ctx, "CCC3003-01", 1, 35, modo="v07")
    assert antiguo.index(JU_7) == 8 and len(antiguo) == 33
    assert [s["idHasta"] for s in nuevo] == [b for b in antiguo if b != JU_7] + [JU_7]
    assert (nuevo[-1]["bloqueado"], nuevo[-1]["motivo"], nuevo[-1]["deltaVentanaCruda"]) == (True, PROTEGIDA, -7)
    assert not any(s["bloqueado"] or s["motivo"] for s in nuevo[:-1])

    dos = sugerencias_detalladas(t["estado"], ctx, "AAA1001-01", 0, 35, modo="v07")
    assert [(s["idHasta"], s["motivo"], s["deltaVentanaCruda"]) for s in dos if s["bloqueado"]] == \
        [(s["idHasta"], s["motivo"], s["deltaVentanaCruda"]) for s in dos[-2:]] == \
        [(JU_7, PROTEGIDA, 0), (MI_5, "ANA ya hace clases ahí (DDD4004-01)", 3)]


def test_c_el_limite_corta_despues_de_ordenar():
    t, _, ctx = _trabajo()
    todas = sugerencias_detalladas(t["estado"], ctx, "CCC3003-01", 1, 35, modo="v07")
    nueve = sugerencias_detalladas(t["estado"], ctx, "CCC3003-01", 1, 9, modo="v07")
    assert nueve == todas[:9] and JU_7 not in [s["idHasta"] for s in nueve]
    assert sugerencias_detalladas(t["estado"], ctx, "CCC3003-01", 1, modo="v07") == todas[:10]


def test_c_todos_bloqueados_conservan_el_orden():
    t, _, ctx = _trabajo()
    ctx["config"] = _cfg(bloquesProtegidos=[f"{d} {b}" for d in ("Lu", "Ma", "Mi", "Ju", "Vi") for b in (
        "1 - 2", "3 - 4", "5 - 6", "7 - 8", "9 - 10", "11 - 12", "13 - 14")])
    r = sugerencias_detalladas(t["estado"], ctx, "CCC3003-01", 1, 35, modo="v07")
    assert all(s["bloqueado"] for s in r)
    assert [s["idHasta"] for s in r] == [s["idHasta"] for s in sugerencias(t["estado"], ctx, "CCC3003-01", 1, 35)]


def test_modo_antiguo_por_defecto_y_modo_desconocido():
    t, _, ctx = _trabajo()
    args = (t["estado"], ctx, "CCC3003-01", 1, 35)
    assert sugerencias_detalladas(*args) == sugerencias_detalladas(*args, modo="antiguo")
    assert [s["idHasta"] for s in sugerencias_detalladas(*args)] == [s["idHasta"] for s in sugerencias(*args)]
    assert conflictos_detallados(None, "X-01", 0, JU_7, protegidos={JU_7: True})[0]["tipo"] == "blando"
    for f in (lambda: sugerencias_detalladas(*args, modo="x"),
              lambda: conflictos_detallados(None, "X-01", 0, 4, modo="x")):
        with pytest.raises(ValueError, match="modo desconocido"):
            f()


# --- D. Laboratorio en dos salas (V-24) ---


@pytest.mark.parametrize("elegida,otra", [(S2, S3), (S3, S2)])
def test_d_las_dos_formas_coinciden(elegida, otra):
    """16/9 de ventana en las dos formas, se elija la sala que se elija."""
    t, cfg, ctx = _trabajo(_con_laboratorio())
    assert _cifras(resumen_de_trabajo(t, ctx)) == (1, 1, 11 / 9, 0.5)
    v = validar_simulacion(t["grilla"], cfg, ctx["recursos"], _p("DDD4004-01", 18, elegida, MI_13, S3))
    assert [(c["columna"], c["columnaDestino"]) for c in v["clases"]] == [(elegida, S3), (otra, S2)]
    repartir = simular_destino(t["grilla"], v, "DDD4004-01", MI_13, leer_b("prediccion.json"), cfg, True, 1,
                               clases=v["clases"])
    for reubicar in (False, True):
        afectados = resumen_tras_movimiento(ctx, "DDD4004-01", MI_5, MI_13, reubicar)["resumen"]
        assert _cifras(repartir["despues"]) == _cifras(afectados) == (1, 1, 16 / 9, 0.5)


def test_d_el_modo_antiguo_sigue_dando_distinto():
    t, cfg, _ = _trabajo(_con_laboratorio())
    r = simular_destino(t["grilla"], {"fila": 18, "columna": S2}, "DDD4004-01", MI_13, leer_b("prediccion.json"), cfg,
                        True, 1, S3 + 1)
    assert r["despues"]["ventanasPorAlumno"] == 15 / 9
    t2 = _mover(t, cfg, "DDD4004-01", 18, S2, MI_5, MI_13, S3)
    assert contexto_de_trabajo(t2, cfg)["bloquesPorParalelo"]["DDD4004-01"] == [MI_5, MI_13]


def test_d_aplicar_mueve_las_dos_en_un_solo_cambio():
    h = _con_laboratorio()
    t, cfg, ctx = _trabajo(h)
    antes = json_js(t)
    t2 = _mover(t, cfg, "DDD4004-01", 18, S2, MI_5, MI_13, S3, modo="v07")
    g = t2["grilla"]
    assert g[22][S3:S3 + 5] == ["DDD4004-1", "LABORATORIO", "ANA", "", 20]  # la celda Sala no se mueve
    assert g[22][S2:S2 + 5] == ["DDD4004-1", "LABORATORIO", "BETO", "", 20]
    assert g[18][S2:S2 + 5] == ["", "", "", "S2", ""] and g[18][S3:S3 + 5] == ["", "", "", "S3", ""]
    (cambio,) = t2["pendientes"]
    assert cambio["texto"] == "DDD4004-01: Mi 5 - 6 → Mi 13 - 14 (S3 y S2)" and len(t2["pila"]) == 1
    assert cambio["formatos"] == [[19, S2 + 1, 23, S3 + 1], [19, S3 + 1, 23, S2 + 1]]
    assert (cambio["fila"], cambio["columna"], cambio["columnaDestino"]) == (19, S2 + 1, S3 + 1)
    # El catálogo rearmado y «solo a los afectados» dejan los mismos bloques.
    incremental = aplicar_movimiento(t["estado"], ctx, "DDD4004-01", MI_5, MI_13)["bloquesPorParalelo"]
    assert contexto_de_trabajo(t2, cfg)["bloquesPorParalelo"] == incremental
    assert json_js(deshacer(t2)) == antes == json_js(t)


def test_d_la_otra_clase_conserva_su_sala_si_esta_libre():
    t, cfg, ctx = _trabajo(_con_laboratorio())
    v = validar_mover(t["grilla"], cfg, ctx["recursos"], _p("DDD4004-01", 18, S2, MI_13, S1), "v07")
    assert [c["columnaDestino"] for c in v["clases"]] == [S1, S3]


def test_tres_salas_nadie_ocupa_la_que_otra_puede_conservar():
    """La de S3 va a S1: la de S1 queda sin la suya y va a S4, no a S2, que es de otra."""
    h = _con_laboratorio()
    h[18][S1:S1 + 5] = ["DDD4004-1", "LABORATORIO", "", "S1", 20]
    h[22][S3] = "RESERVADO"
    for f in h:  # una cuarta sala, más grande: S2 (30 cupos) sería la preferida de la clase sin sala
        f[18:18] = ["", "", "", "", ""]
    h[0][18:20] = ["S4", "capac: 90"]
    h[1][18:23] = h[1][S3:S3 + 5]
    t, cfg, ctx = _trabajo(h)
    v = validar_mover(t["grilla"], cfg, ctx["recursos"], _p("DDD4004-01", 18, S3, MI_13, S1), "v07")
    assert {c["columna"]: c["columnaDestino"] for c in v["clases"]} == {S3: S1, S1: 18, S2: S2}


def test_la_replica_y_la_a3_acompanan_a_cada_clase():
    """S2 es réplica de S1. La clase elegida pide la A3 y va a S1 con su réplica; la otra, en S4."""
    h = leer_b("horario.json")
    h[18][S1:S1 + 5] = ["DDD4004-1", "LABORATORIO", "ANA", "A3*", 20]
    h[18][S2:S2 + 5] = ["DDD4004-1", "LABORATORIO", "ANA", "S2", 20]
    h[18][S3:S3 + 5] = ["DDD4004-1", "LABORATORIO", "BETO", "S3", 20]
    t, cfg, _ = _trabajo(h, _cfg(salasReplica={"S2": "S1"}))
    t2 = _mover(t, cfg, "DDD4004-01", 18, S1, MI_5, MI_13, S1, modo="v07")
    g = t2["grilla"]
    assert [g[22][c] for c in (S1, S2, S3)] == ["DDD4004-1"] * 3 and g[22][S1 + 3] == "A3*"
    assert g[18][3:18] == ["", "", "", "S1", "", "", "", "", "S2", "", "", "", "", "S3", ""]
    assert t2["pendientes"][0]["texto"] == "DDD4004-01: Mi 5 - 6 → Mi 13 - 14 (S1 y S3) + su réplica"
    assert json_js(deshacer(t2)) == json_js(t)
    # Elegir la celda de la réplica es elegir su sala real.
    assert json_js(_mover(t, cfg, "DDD4004-01", 18, S2, MI_5, MI_13, S1, modo="v07")) == json_js(t2)


def test_la_otra_sala_se_elige_con_los_estudiantes_de_su_clase():
    """35 estudiantes no caben en S2 (30): la otra clase va a S1 (40)."""
    h = _con_laboratorio()
    h[18][S3 + 4] = 35
    t, cfg, ctx = _trabajo(h)
    assert [c["columnaDestino"] for c in validar_mover(t["grilla"], cfg, ctx["recursos"], LAB, "v07")["clases"]] == [S3, S1]


def test_el_bloque_de_origen_sale_de_la_grilla():
    t, cfg, _ = _trabajo()
    texto = _mover(t, cfg, "CCC3003-01", 3, S3, 5, 9, S3, modo="v07")["pendientes"][0]["texto"]  # 5 no es el suyo
    assert texto == "CCC3003-01: Lu 3 - 4 → Ma 5 - 6 (S3)"


def test_dos_clases_con_replica_dan_una_sola_nota():
    """S2 es réplica de S1 y S4 de S3: las dos acompañan a su clase."""
    h = _con_laboratorio()
    for f in h:
        f[18:18] = ["", "", "", "", ""]
    h[0][18] = "S4"
    h[1][18:23] = h[1][S3:S3 + 5]
    for c in (S1, S2, S3, 18):
        h[18][c:c + 3] = ["DDD4004-1", "LABORATORIO", "ANA"]
    t, cfg, _ = _trabajo(h, _cfg(salasReplica={"S2": "S1", "S4": "S3"}))
    t2 = _mover(t, cfg, "DDD4004-01", 18, S1, MI_5, MI_13, S1, modo="v07")
    assert [t2["grilla"][22][c] for c in (S1, S2, S3, 18)] == ["DDD4004-1"] * 4
    assert t2["pendientes"][0]["texto"].endswith("(S1 y S3) + su réplica")


def test_las_replicas_se_miran_antes_de_mover():
    """S1 no tiene nombre en la fila 1: lo da la celda Sala de Mi 13-14, que la A3 de la primera
    clase reemplaza. La réplica de la segunda se quita igual."""
    h = _con_laboratorio()
    for f in h[2:]:
        f[S1 + 3] = ""
    h[0][S1], h[22][S1 + 3] = "", "LAB 1"
    h[18][S1:S1 + 5] = h[18][S2:S2 + 5] = ["DDD4004-1", "LABORATORIO", "ANA", "", 20]
    h[18][S3 + 3] = "A3*"
    t, cfg, _ = _trabajo(h, _cfg(salasReplica={"S2": "LAB 1"}))
    t2 = _mover(t, cfg, "DDD4004-01", 18, S3, MI_5, MI_13, S1, modo="v07")
    g = t2["grilla"]
    assert [g[18][c] for c in (S1, S2, S3)] == ["", "", ""]
    assert [g[22][c] for c in (S1, S2, S3)] == ["DDD4004-1", "", "DDD4004-1"]
    assert t2["pendientes"][0]["texto"].endswith(" · se quita su réplica")


# --- Agregadas en la revisión independiente (H2): errores a propósito que nada detectaba ---


def test_revision_la_replica_de_la_otra_clase():
    """S2 es réplica de S1. La elegida (S3) toma S1, así que la otra va a S3 aunque sus 25 no quepan:
    S2 no es una sala de verdad. Su réplica no queda en el origen y deshacer la devuelve."""
    h = _con_laboratorio()
    h[18][S1:S1 + 5] = ["DDD4004-1", "LABORATORIO", "ANA", "S1", 25]
    cfg = _cfg(salasReplica={"S2": "S1"})
    t, _, ctx = _trabajo(h, cfg)
    p = _p("DDD4004-01", 18, S3, MI_13, S1)
    v = validar_mover(h, cfg, ctx["recursos"], p, "v07")
    assert [(c["columna"], c["columnaDestino"], c["columnaReplica"]) for c in v["clases"]] == [(S3, S1, -1), (S1, S3, S2)]
    t2 = _mover(t, cfg, "DDD4004-01", 18, S3, MI_5, MI_13, S1, modo="v07")
    assert [t2["grilla"][18][c] for c in (S1, S2, S3)] == ["", "", ""]
    assert [t2["grilla"][22][c] for c in (S1, S2, S3)] == ["DDD4004-1", "", "DDD4004-1"]
    assert json_js(deshacer(t2)) == json_js(t)
    r = simular_destino(h, v, "DDD4004-01", MI_13, leer_b("prediccion.json"), cfg, True, 1, clases=v["clases"])
    assert r["despues"]["ventanasPorAlumno"] == 16 / 9  # con la réplica en Mi 5-6 serían 15/9
    h[22][S3] = "RESERVADO"  # la réplica no cuenta como sala en el mensaje
    assert validar_mover(h, cfg, ctx["recursos"], p, "v07")["error"] == \
        "No hay salas libres en Mi 13 - 14 para las 2 salas de DDD4004-01."


def test_revision_el_bloque_de_origen_en_dos_filas():
    """Mi 5-6 está en dos filas, con una clase en S2 de cada una: van las dos, y la de la segunda fila
    busca sala con sus 35 estudiantes (S1, 40 cupos), no con los 20 de la elegida (S3)."""
    h = leer_b("horario.json")
    h.append(copy.deepcopy(h[18]))
    h[37][S2 + 4] = 35
    t, cfg, _ = _trabajo(h)
    t2 = _mover(t, cfg, "DDD4004-01", 18, S2, MI_5, MI_13, S2, modo="v07")
    g = t2["grilla"]
    assert (g[18][S2], g[37][S2]) == ("", "") and [g[22][c] for c in (S1, S2, S3)] == ["DDD4004-1", "DDD4004-1", ""]
    assert contexto_de_trabajo(t2, cfg)["bloquesPorParalelo"]["DDD4004-01"] == [MI_13]
    assert json_js(deshacer(t2)) == json_js(t)


def test_revision_un_bloqueo_no_esconde_los_demas_avisos():
    """El laboratorio a Lu 1-2: ANA está ocupada (bloquea) y BETO no está disponible (avisa)."""
    h = _con_laboratorio()
    h[2][18] = "A, C, D"
    t, cfg, ctx = _trabajo(h)
    v = validar_simulacion(t["grilla"], cfg, ctx["recursos"], _p("DDD4004-01", 18, S2, 0, S3))
    assert v["error"].startswith("No hay salas libres")  # en Lu 1-2 solo queda S3
    h[2][S2:S2 + 5] = [""] * 5
    t, cfg, ctx = _trabajo(h)
    v = validar_simulacion(t["grilla"], cfg, ctx["recursos"], _p("DDD4004-01", 18, S2, 0, S3))
    assert v["motivo"] == "ANA ya hace clases ahí (AAA1001-01)"
    assert [(a["codigo"], a["profesor"]) for a in v["avisos"]] == [("no_disponible", "BETO")]


def test_revision_sin_configuracion_ni_recursos_la_clave_por_defecto_bloquea():
    assert validar_mover(leer_b("horario.json"), None, None, CCC, "v07")["codigo"] == "clave_protegida"


def test_revision_la_excepcion_se_guarda_sin_espacios_sobrantes():
    t, cfg, ctx = _trabajo()
    v = validar_mover(t["grilla"], cfg, ctx["recursos"], CCC, "v07", {k: f" {x} " for k, x in EXCEPCION.items()})
    assert {k: v["excepcion"][k] for k in EXCEPCION} == EXCEPCION


def test_mover_juntas_con_una_clase_es_mover_en_grilla():
    h = leer_b("horario.json")
    una = [{"fila": 3, "columna": S3, "columnaDestino": S1}]
    copia = copy.deepcopy(h)
    assert mover_juntas(h, una, 11, "CCC3003-01") == mover_en_grilla(h, una[0], 11, S1, "CCC3003-01")
    assert h == copia


def test_modo_v09_el_laboratorio_de_servicio_se_mueve_entero():
    """«MAT1000-X» y «MAT1000-01» son el mismo paralelo en "v09": van juntas."""
    h = leer_b("horario.json")
    h[9][S1], h[9][S2:S2 + 5] = "MAT1000-X", ["MAT1000-01", "LABORATORIO", "", "S2", 20]
    t, cfg, _ = _trabajo(h, _cfg(modoNormalizacion="v09"))
    t2 = _mover(t, cfg, "MAT1000-01", 9, S1, 7, MI_13, S1, modo="v07")
    assert [t2["grilla"][22][c] for c in (S1, S2)] == ["MAT1000-X", "MAT1000-01"]
    assert 7 not in contexto_de_trabajo(t2, cfg)["bloquesPorParalelo"]["MAT1000-01"]


# --- E. Faltan salas ---


def test_e_si_faltan_salas_no_se_mueve_ninguna():
    h = _con_laboratorio()
    h[25][S3] = "RESERVADO"  # Ju 5-6: S2 ocupada por BBB2002-1, queda S1
    t, cfg, ctx = _trabajo(h)
    p = _p("DDD4004-01", 18, S2, JU_5, S1)
    esperado = {"error": "No hay salas libres en Ju 5 - 6 para las 2 salas de DDD4004-01.", "codigo": "sin_sala_libre"}
    assert validar_mover(t["grilla"], cfg, ctx["recursos"], p, "v07") == esperado
    assert validar_simulacion(t["grilla"], cfg, ctx["recursos"], p) == esperado
    assert "error" not in validar_mover(t["grilla"], cfg, ctx["recursos"], p)  # el antiguo mueve una
    with pytest.raises(MovimientoBloqueado) as e:
        _mover(t, cfg, "DDD4004-01", 18, S2, MI_5, JU_5, S1, modo="v07")
    assert e.value.codigo == "sin_sala_libre"


# --- Simular un destino bloqueado, cambiar de sala y eliminar ---


def test_simular_un_destino_bloqueado_no_es_un_error():
    t, cfg, ctx = _trabajo()
    v = validar_simulacion(t["grilla"], cfg, ctx["recursos"], CCC)
    assert (v["bloqueado"], v["motivo"], [a["codigo"] for a in v["avisos"]]) == (True, PROTEGIDA, ["no_disponible"])
    libre = validar_simulacion(t["grilla"], cfg, ctx["recursos"], {**CCC, "destino": 9})
    assert (libre["bloqueado"], libre["motivo"]) == (False, None) and "bloqueos" not in libre
    # Con los dos bloqueos, el motivo es el que no tiene excepción.
    cfg2 = _cfg(bloquesProtegidos=["Mi 5 - 6"])
    dos = validar_simulacion(t["grilla"], cfg2, ctx["recursos"], _p("AAA1001-01", 2, S1, MI_5, S3))
    assert dos["motivo"] == "ANA ya hace clases ahí (DDD4004-01)"


def test_cambiar_de_sala_y_eliminar_tocan_solo_la_clase_elegida():
    t, cfg, ctx = _trabajo(_con_laboratorio(), _cfg(bloquesProtegidos=["Mi 5 - 6"]))
    mismo = validar_mover(t["grilla"], cfg, ctx["recursos"], _p("DDD4004-01", 18, S2, MI_5, S1), "v07")
    assert mismo["soloSala"] and len(mismo["clases"]) == 1 and mismo["avisos"] == []  # ni bloqueo ni excepción
    e = next(x for x in construir_catalogo(t["grilla"], cfg)["entradas"] if (x["fila"], x["columna"]) == (18, S2))
    movida = aplicar_cambio_sala(t, cfg, e, "DDD4004-01", S1)["grilla"][18]
    assert [movida[c] for c in (S1, S2, S3)] == ["DDD4004-1", "", "DDD4004-1"]
    sin = eliminar_clase(t, cfg, leer_b("prediccion.json"), e, "DDD4004-01")["grilla"][18]
    assert [sin[c] for c in (S1, S2, S3)] == ["", "", "DDD4004-1"]


# --- En grillas inventadas ---


def test_las_dos_formas_dejan_los_mismos_bloques_en_grillas_inventadas():
    """Cada clase a cada bloque: el catálogo rearmado tiene los bloques de «solo los afectados»,
    no se pierde ni se duplica ninguna clase, y con una sala el resultado es el del modo antiguo."""
    varias = 0
    for semilla in range(8):
        h, _ = grilla_inventada(semilla, salas=5)
        cfg = _cfg(bloquesProtegidos=[])
        cat = construir_catalogo(h, cfg)
        cuenta = Counter(f[c] for f in h[2:] for c in cat["columnasDeSala"] if f[c])
        for e in cat["entradas"]:
            for destino in range(35):
                p = _p(e["paralelo"], e["fila"], e["columna"], destino, -2)
                libres = salas_libres(h, 2 + destino, -1, None, cfg)
                if not libres or destino in cat["bloquesPorParalelo"][e["paralelo"]]:
                    continue
                v = validar_mover(h, cfg, None, {**p, "columnaDestino": libres[0]["columna"]}, "v07")
                if "error" in v:
                    assert v["codigo"] == "sin_sala_libre" and len(libres) < 5
                    continue
                g, _, _ = mover_juntas(h, v["clases"], v["filaDestino"], e["paralelo"], cfg)
                esperado = bloques_con_movimiento(cat["bloquesPorParalelo"], e["paralelo"], e["bloque"], destino)
                assert construir_catalogo(g, cfg)["bloquesPorParalelo"] == esperado
                assert Counter(f[c] for f in g[2:] for c in cat["columnasDeSala"] if f[c]) == cuenta
                if len(v["clases"]) > 1:
                    varias += 1
                else:
                    assert g == mover_en_grilla(h, e, v["filaDestino"], v["columnaDestino"], e["paralelo"], cfg)[0]
    assert varias > 100
