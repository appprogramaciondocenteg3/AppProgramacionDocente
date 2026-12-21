"""Aplicar un movimiento a la estimación (R-MOV-02 y R-MOV-03, HANDOFF §5.4).

Las dos formas de ``pfAplicarMovimiento_``: sin reubicar (los inscritos se quedan en su
paralelo) y reubicando (el que queda peor vuelve a elegir sobre el horario nuevo y se
queda con lo nuevo solo si le conviene). Es la forma «mover solo a los afectados» de
A8/V-08; «repartir de nuevo a todos» es la verificación completa (Sesión 11).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from motor.azar import mulberry32
from motor.catalogo import claves_texto, normalizacion_de, ocupacion_completa, ocupacion_desde_fotografia
from motor.constantes import etiqueta_bloque
from motor.fotografia import asignar_alumno, nuevo_memo, sumar_ocupacion_rapida
from motor.formato import numero_js, orden_utf16_js
from motor.metricas import VENTANAS_ANTIGUO, metricas_alumno, modo_ventanas_de_config
from motor.movimientos.estado import (bloques_con_movimiento, clonar_estado, id_numerico,
                                      mover_en_histograma_ordenado, sin_prototipo)
from motor.movimientos.incremental import metricas_tras_mover, preparar_movimiento
from motor.resumen import armar_resumen
from motor.objeto_js import clave_js, igual_estricto, indice_js, ordenar_claves, verdadero

Movimiento = dict[str, Any]


def _cambiar(ocupacion: dict[str, Any], paralelos: Any, signo: int) -> None:
    """``pfCambiarOcupacion_`` sin reordenar las claves: esta ocupación es interna."""
    for p in paralelos:
        sumar_ocupacion_rapida(ocupacion, p, signo)


def _curso(norm: Any, memo: dict[str, Any], p: object) -> Any:
    """``norm.curso(p)``, una vez por paralelo de texto (es una función pura de ``p``)."""
    if type(p) is not str:
        return norm.curso(p)
    c = memo.get(p)
    if c is None:
        c = memo[p] = norm.curso(p)
    return c


def aplicar_movimiento(estado: Mapping[str, Any], contexto: Mapping[str, Any], paralelo: str,
                       bloque_desde: object, bloque_hasta: object,
                       opciones: Mapping[str, Any] | None = None) -> Movimiento:
    """Estado nuevo y detalle de mover ``paralelo`` de ``bloque_desde`` a ``bloque_hasta``.

    Devuelve ``{estado, bloquesPorParalelo, reubicaciones, resumen}``; ``resumen`` tiene
    las claves de JS en su orden (``deltaChoques``, ``deltaAlumnosConChoque``…). Las
    cifras están en alumnos simulados.

    - Los ids de bloque son números (``int``): un texto lanza ``TypeError`` (en JS ``"4"``
      no es ``===`` a ``4``; la API convierte con ``int``). Un destino fuera de 0…34 se
      acepta como en JS: queda en los bloques nuevos y no cuenta en las cifras.
    - ``opciones``: ``reubicar`` (verdadero de JS) y ``prep`` (una preparación de
      ``preparar_movimiento``; se usa si es del mismo paralelo y origen, ``===``).
    - Reubicando: un ``mulberry32(config["semilla"])`` nuevo en cada llamada; la
      ocupación es ``contexto["ocupacion"]`` (o la de la fotografía), copiada. Quien
      empeora (más choques o más ventana penalizada) vuelve a elegir con
      ``asignar_alumno`` sobre los bloques nuevos; la elección se recuerda por
      combinación de asignaturas (``firma``, ordenada por UTF-16) y se reutiliza
      aunque la ocupación haya cambiado, como el original. Se acepta si deja menos
      choques, o los mismos y menos ventana penalizada.
    - No modifica ``estado`` ni el contexto (la preparación queda como estaba).

    Sesión Rendimiento: las reubicaciones de una llamada comparten un memo (``nuevo_memo``) de los
    bloques nuevos, la asignatura de cada paralelo se calcula una vez y los histogramas se reordenan
    solo cuando entra o sale una casilla. Mismo resultado.

    Origen: PF_Todo.gs › pfAplicarMovimiento_
    """
    id_numerico(bloque_desde, "bloque_desde")
    id_numerico(bloque_hasta, "bloque_hasta")
    op = opciones if verdadero(opciones) else {}
    reubicar = verdadero(op.get("reubicar"))
    fotografia = contexto["fotografia"]
    cfg = contexto["config"]
    ventana_ideal = cfg.get("ventanaIdeal")
    modo_ventanas = modo_ventanas_de_config(cfg)  # RC3
    bloques_nuevos = bloques_con_movimiento(contexto["bloquesPorParalelo"], paralelo, bloque_desde, bloque_hasta)

    nuevo = clonar_estado(estado)
    k = clave_js(paralelo)
    sin_prototipo(contexto["indice"], k, "paralelo")
    afectados = contexto["indice"].get(k) or []
    prep = op.get("prep")
    if not (verdadero(prep) and igual_estricto(prep["paralelo"], paralelo)
            and igual_estricto(prep["desde"], bloque_desde)
            and prep.get("modoVentanas", VENTANAS_ANTIGUO) == modo_ventanas):  # RC3: otro modo, se rehace
        prep = preparar_movimiento(contexto, paralelo, bloque_desde)
    cambiaron = nuevos_choques = 0
    peor_ventana: float = 0
    d_choques_fijo = 0
    d_ventana_fijo: float = 0
    d_alumnos_choque = d_alumnos_choque_fijo = 0
    reubicaciones: list[dict[str, Any]] = []
    salen = 0

    ocupacion: dict[str, Any] = {}
    rnd = None
    curso_paralelos: Any = None
    if reubicar:
        base = contexto.get("ocupacion")
        base = base if verdadero(base) else ocupacion_desde_fotografia(fotografia)
        ocupacion = dict(base)
        claves_texto(ocupacion)
        ocupacion = ordenar_claves(ocupacion)
        rnd = mulberry32(cfg.get("semilla"))
        curso_paralelos = contexto["catalogo"]["cursoParalelos"]
    memo: dict[str, dict[str, Any]] = {}
    norm = normalizacion_de(contexto.get("catalogo"))  # el modo del catálogo (Sesión RC1b)
    memo_bloques = nuevo_memo()  # bloques_nuevos no cambia en esta llamada
    curso_de: dict[str, Any] = {}

    for i, idx in enumerate(afectados):
        paralelos = indice_js(fotografia, idx)
        al = prep["alumnos"][i]
        antes = al["antes"]
        despues = metricas_tras_mover(al, prep, bloque_hasta)
        d_choques_fijo += despues["choques"] - antes["choques"]
        d_ventana_fijo += despues["ventanaCruda"] - antes["ventanaCruda"]
        d_alumnos_choque_fijo += (1 if despues["choques"] > 0 else 0) - (1 if antes["choques"] > 0 else 0)

        final = despues
        if reubicar and (despues["choques"] > antes["choques"] or despues["ventana"] > antes["ventana"]):
            cursos = [_curso(norm, curso_de, p) for p in paralelos]
            _cambiar(ocupacion, paralelos, -1)
            firma = ",".join(sorted(cursos, key=orden_utf16_js))
            sin_prototipo(memo, firma, "combinación de asignaturas")
            guardado = memo.get(firma)
            if guardado is not None:
                otra, m = guardado["otra"], guardado["m"]
                _cambiar(ocupacion, otra, 1)
            else:
                otra = asignar_alumno(cursos, curso_paralelos, bloques_nuevos, ocupacion, cfg, rnd, memo=memo_bloques)
                m = metricas_alumno(otra, bloques_nuevos, ventana_ideal, modo_ventanas=modo_ventanas)
                memo[firma] = {"otra": otra, "m": m}
            if m["choques"] < despues["choques"] or (
                    m["choques"] == despues["choques"] and m["ventana"] < despues["ventana"]):
                final = m
                reubicaciones.append({"alumno": idx, "paralelos": otra})
                if not any(igual_estricto(p, paralelo) for p in otra):
                    salen += 1
            else:
                _cambiar(ocupacion, otra, -1)
                _cambiar(ocupacion, paralelos, 1)

        d_alumnos_choque += (1 if final["choques"] > 0 else 0) - (1 if antes["choques"] > 0 else 0)
        if (antes["ventana"] == final["ventana"] and antes["ventanaCruda"] == final["ventanaCruda"]
                and antes["choques"] == final["choques"]):
            continue
        # clonar_estado los deja en el orden de JS (Sesión Rendimiento)
        mover_en_histograma_ordenado(nuevo["histVentanaCruda"], antes["ventanaCruda"], final["ventanaCruda"])
        mover_en_histograma_ordenado(nuevo["histChoques"], antes["choques"], final["choques"])
        nuevo["totVentana"] += final["ventana"] - antes["ventana"]
        nuevo["totVentanaCruda"] += final["ventanaCruda"] - antes["ventanaCruda"]
        nuevo["totChoques"] += final["choques"] - antes["choques"]
        if final["choques"] > antes["choques"]:
            nuevos_choques += final["choques"] - antes["choques"]
        if final["ventanaCruda"] - antes["ventanaCruda"] > peor_ventana:
            peor_ventana = final["ventanaCruda"] - antes["ventanaCruda"]
        cambiaron += 1

    return {
        "estado": nuevo,
        "bloquesPorParalelo": bloques_nuevos,
        "reubicaciones": reubicaciones,
        "resumen": {
            "paralelo": paralelo,
            "desde": etiqueta_bloque(bloque_desde),
            "hacia": etiqueta_bloque(bloque_hasta),
            "idDesde": bloque_desde,
            "idHasta": bloque_hasta,
            "alumnosEnParalelo": len(afectados),
            "alumnosQueCambian": cambiaron,
            "deltaChoques": nuevo["totChoques"] - estado["totChoques"],
            "deltaVentanaCruda": nuevo["totVentanaCruda"] - estado["totVentanaCruda"],
            "deltaAlumnosConChoque": d_alumnos_choque,
            "deltaAlumnosConChoqueSinReubicar": d_alumnos_choque_fijo,
            "deltaChoquesSinReubicar": d_choques_fijo,
            "deltaVentanaCrudaSinReubicar": d_ventana_fijo,
            "reubicados": len(reubicaciones),
            "salenDelParalelo": salen,
            "choquesNuevos": nuevos_choques,
            "peorEmpeoramientoVentana": peor_ventana,
        },
    }


def resumen_tras_movimiento(ctx: Mapping[str, Any], paralelo: str, desde: object, hasta: object,
                            reubicar: object = False) -> dict[str, Any]:
    """Cómo quedaría el resumen (``armar_resumen``) si se aplicara el movimiento.

    ``ctx`` es un contexto con además ``estado``, ``replicas`` y ``busquedaLocal``. No
    toca el contexto. ``reubicados`` está dividido por ``replicas || 1``, como el resumen.
    Los ids de bloque deben ser números (``TypeError`` si no, como ``aplicar_movimiento``).

    Origen: PF_Todo.gs › pfResumenTrasMovimiento_
    """
    mov = aplicar_movimiento(ctx["estado"], ctx, paralelo, desde, hasta, {"reubicar": verdadero(reubicar)})
    foto_despues = list(ctx["fotografia"])
    for r in mov["reubicaciones"]:
        foto_despues[r["alumno"]] = r["paralelos"]
    cat_despues = dict(ctx["catalogo"])
    cat_despues["bloquesPorParalelo"] = mov["bloquesPorParalelo"]
    replicas = ctx.get("replicas")
    r = replicas if verdadero(replicas) else 1
    return {
        "resumen": armar_resumen(cat_despues, ocupacion_completa(ctx["catalogo"], foto_despues), mov["estado"],
                                 replicas, ctx.get("busquedaLocal"), 8, foto_despues),
        "reubicados": len(mov["reubicaciones"]) / numero_js(r),
    }


__all__ = ["Movimiento", "aplicar_movimiento", "resumen_tras_movimiento"]
