"""Diagnósticos de salas: A3 (R-DIA-04), PISCIS → sala propia (R-DIA-05) y distribución
por capacidad (R-DIA-06).

HANDOFF §4.9; specs/diagnosticos-exportar/SPEC.md. ``salas_info`` es el de la grilla
cargada (``comun.info_salas``, aviso H5 de la revisión de la Sesión 11).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import columnas_replica, normalizacion_de
from motor.catalogo.grilla import celda
from motor.cambios.grilla import estudiantes_de_celda, fila_de_bloque, fila_js, salas_libres
from motor.diagnosticos.comun import (SALAS_PROPIAS, entradas_con_profesores, es_a3, es_prestacion, grupo_sala,
                                      prioridad_act, sobra)
from motor.objeto_js import clave_js, igual_estricto, ordenar_claves, ordenar_v8, verdadero

_RONDAS = 50


def _info(salas_info: Mapping[int, Mapping[str, Any]], columna: object) -> Mapping[str, Any]:
    return salas_info.get(columna, {}) if isinstance(columna, int) else {}


def _estudiantes(grilla: Sequence[Any], e: Mapping[str, Any]) -> Any:
    """``pfEstudiantesDeCelda_(grilla[e.fila], e.columna) || 0``."""
    v = estudiantes_de_celda(fila_js(grilla, e["fila"]), e["columna"])
    return v if verdadero(v) else 0


def solicitudes_a3(grilla: Sequence[Any], catalogo: Mapping[str, Any],
                   recursos: Mapping[str, Any] | None = None) -> dict[int, list[Any]]:
    """Clases (no réplica) que piden la sala A3, por bloque: ``{id: [entradas]}`` con los ids
    de menor a mayor (orden de ``for…in``). Hay error si un bloque tiene más de una.

    Origen: PF_App.html › solicitudesA3
    """
    por: dict[str, list[Any]] = {}
    for e in entradas_con_profesores(catalogo, recursos):
        if es_a3(grilla, e):
            por.setdefault(clave_js(e["bloque"]), []).append(e)
    return {int(k) if k.isdigit() else k: v for k, v in ordenar_claves(por).items()}  # type: ignore[misc]


def sugerencias_salas_propias(grilla: Sequence[Any], catalogo: Mapping[str, Any], recursos: Mapping[str, Any] | None,
                              config: Mapping[str, Any] | None,
                              salas_info: Mapping[int, Mapping[str, Any]]) -> dict[str, Any]:
    """Para cada clase de una asignatura propia (no de servicio, no de prestación, no A3)
    en una sala del pool (PISCIS), una sala IBC o SIB libre del mismo bloque en la que
    quepa. Primero cátedras y talleres, después laboratorios y ayudantías, y dentro de
    cada una las de más alumnos; cada sala se sugiere una vez por bloque; en talleres
    Génesis primero, en cátedras al final; luego la más chica.

    ``{sugerencias: [{e, est, sala, cabe, principal}], piscisSinEspacio}``: en JS el
    segundo es una global que la función escribe.

    Origen: PF_App.html › sugerenciasSalasPropias
    """
    norm = normalizacion_de(catalogo)  # el modo con que se armó el catálogo (Sesión RC1b)
    cands = []
    for e in entradas_con_profesores(catalogo, recursos):
        info = _info(salas_info, e["columna"])
        cur = norm.curso(e["paralelo"])
        if (not verdadero(e.get("replica")) and verdadero(info.get("pool")) and not norm.externo(e["paralelo"])
                and not es_prestacion(config, cur) and not es_a3(grilla, e)):
            cands.append({"e": e, "est": _estudiantes(grilla, e)})
    cands = ordenar_v8(cands, lambda a, b: (prioridad_act(a["e"].get("actividad"))
                                            - prioridad_act(b["e"].get("actividad"))) or (b["est"] - a["est"]),
                       total=True)
    usadas: dict[Any, dict[Any, bool]] = {}
    out = []
    sin_espacio = 0
    for c in cands:
        e = c["e"]
        u = usadas.setdefault(e["fila"], {})
        libres = [o for o in salas_libres(grilla, e["fila"], -1, c["est"] if verdadero(c["est"]) else None, config)
                  if not verdadero(_info(salas_info, o["columna"] - 1).get("pool"))
                  and _info(salas_info, o["columna"] - 1).get("tipo") in SALAS_PROPIAS and not u.get(o["columna"])]
        if not libres:
            continue
        taller = e.get("actividad") == "TALLER"

        def orden(x: Mapping[str, Any], y: Mapping[str, Any], taller: bool = taller) -> float:
            gx = 1 if verdadero(_info(salas_info, x["columna"] - 1).get("genesis")) else 0
            gy = 1 if verdadero(_info(salas_info, y["columna"] - 1).get("genesis")) else 0
            pref = (gy - gx) if taller else (gx - gy)
            cx = x["capacidad"] if verdadero(x["capacidad"]) else 999
            cy = y["capacidad"] if verdadero(y["capacidad"]) else 999
            return pref or (cx - cy)

        caben = ordenar_v8([o for o in libres if o["cabe"]], orden, total=True)
        if not caben:
            sin_espacio += 1
            continue
        sala = caben[0]
        u[sala["columna"]] = True
        out.append({"e": e, "est": c["est"], "sala": sala, "cabe": True,
                    "principal": prioridad_act(e.get("actividad")) == 0})
    return {"sugerencias": out, "piscisSinEspacio": sin_espacio}


def clases_movibles_de_sala(fila: int, grilla: Sequence[Any], catalogo: Mapping[str, Any],
                            recursos: Mapping[str, Any] | None, config: Mapping[str, Any] | None,
                            salas_info: Mapping[int, Mapping[str, Any]]) -> list[Any]:
    """Clases de la fila (bloque) que se pueden cambiar de sala: de asignaturas propias, sin
    réplica, no A3, en una sala de capacidad conocida.

    Origen: PF_App.html › clasesMoviblesDeSala
    """
    rep = columnas_replica(grilla, config)
    norm = normalizacion_de(catalogo)
    salida = []
    for e in entradas_con_profesores(catalogo, recursos):
        if not igual_estricto(e["fila"], fila) or verdadero(e.get("replica")):
            continue
        info = _info(salas_info, e["columna"])
        cur = norm.curso(e["paralelo"])
        if (not verdadero(info.get("capacidad")) or norm.externo(e["paralelo"]) or es_prestacion(config, cur)
                or es_a3(grilla, e)):
            continue
        if e["columna"] in rep["real"]:
            fila_g = fila_js(grilla, e["fila"])
            if norm.paralelo_comparable(celda(fila_g, rep["real"][e["columna"]])) == e["paralelo"]:
                continue  # con réplica
        salida.append(e)
    return salida


def sugerencias_distribucion(grilla: Sequence[Any], catalogo: Mapping[str, Any], recursos: Mapping[str, Any] | None,
                             config: Mapping[str, Any] | None,
                             salas_info: Mapping[int, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Por bloque, cambios de sala que bajan los alumnos sobre la capacidad, uno a uno (el
    que más baje: a una sala libre o un intercambio), hasta 50 vueltas o hasta que ninguno
    baje. Génesis con Génesis; el resto entre sí. No toca la grilla.

    ``[{id, tipo: "mover"|"intercambio", a: {e, est, de, a}, b?, antes, despues}]``.

    Origen: PF_App.html › sugerenciasDistribucion
    """
    out: list[dict[str, Any]] = []
    for id_bloque in range(35):
        fila = fila_de_bloque(grilla, id_bloque)
        if fila < 0:
            continue
        clases = [{"e": e, "est": _estudiantes(grilla, e), "col": e["columna"]}
                  for e in clases_movibles_de_sala(fila, grilla, catalogo, recursos, config, salas_info)]
        if not clases:
            continue
        libres = [o["columna"] - 1 for o in salas_libres(grilla, fila, -1, None, config)
                  if verdadero(_info(salas_info, o["columna"] - 1).get("capacidad"))]

        def s(est: Any, col: Any) -> Any:
            return sobra(salas_info, est, col)

        for _ in range(_RONDAS):
            mejor: dict[str, Any] | None = None
            for x in clases:
                s0 = s(x["est"], x["col"])
                if not verdadero(s0):
                    continue
                for c in libres:
                    if grupo_sala(salas_info, c) != grupo_sala(salas_info, x["col"]):
                        continue
                    g = s0 - s(x["est"], c)
                    if g > 0 and (mejor is None or g > mejor["ganancia"] or (
                            g == mejor["ganancia"] and _menor_capacidad(salas_info, c, mejor.get("c")))):
                        mejor = {"ganancia": g, "tipo": "mover", "x": x, "c": c}
                for y in clases:
                    if y is x or grupo_sala(salas_info, y["col"]) != grupo_sala(salas_info, x["col"]):
                        continue
                    g = (s0 + s(y["est"], y["col"])) - (s(x["est"], y["col"]) + s(y["est"], x["col"]))
                    if g > 0 and (mejor is None or g > mejor["ganancia"]):
                        mejor = {"ganancia": g, "tipo": "intercambio", "x": x, "y": y}
            if mejor is None:
                break
            antes = sum_js(s(z["est"], z["col"]) for z in clases)
            x = mejor["x"]
            op: dict[str, Any] = {"id": id_bloque, "tipo": mejor["tipo"], "a": {"e": x["e"], "est": x["est"], "de": x["col"]}}
            if mejor["tipo"] == "mover":
                op["a"]["a"] = mejor["c"]
                libres = [c for c in libres if c != mejor["c"]] + [x["col"]]
                x["col"] = mejor["c"]
            else:
                y = mejor["y"]
                op["b"] = {"e": y["e"], "est": y["est"], "de": y["col"], "a": x["col"]}
                op["a"]["a"] = y["col"]
                x["col"], y["col"] = y["col"], x["col"]
            op["antes"] = antes
            op["despues"] = sum_js(s(z["est"], z["col"]) for z in clases)
            out.append(op)
    return out


def _menor_capacidad(salas_info: Mapping[int, Mapping[str, Any]], c: int, otra: object) -> bool:
    """``salasInfo[c].capacidad < (salasInfo[otra] || {}).capacidad`` (``undefined``: falso)."""
    a = _info(salas_info, c).get("capacidad")
    b = _info(salas_info, otra).get("capacidad")
    return a is not None and b is not None and a < b


def sum_js(valores: Any) -> Any:
    """``reduce((t, z) => t + z, 0)``."""
    t: Any = 0
    for v in valores:
        t += v
    return t


def sobrecupo_total(grilla: Sequence[Any], catalogo: Mapping[str, Any],
                    salas_info: Mapping[int, Mapping[str, Any]]) -> dict[str, Any]:
    """Clases sobre la capacidad de su sala en todo el horario (solo salas de capacidad
    conocida): ``{clases, alumnos}`` (alumnos de más).

    Origen: PF_App.html › sobrecupoTotal
    """
    n = 0
    alumnos: Any = 0
    for e in catalogo["entradas"]:
        if verdadero(e.get("replica")):
            continue
        sb = sobra(salas_info, estudiantes_de_celda(fila_js(grilla, e["fila"]), e["columna"]), e["columna"])
        if verdadero(sb):
            n += 1
            alumnos += sb
    return {"clases": n, "alumnos": alumnos}


__all__ = ["clases_movibles_de_sala", "sobrecupo_total", "solicitudes_a3", "sugerencias_distribucion",
           "sugerencias_salas_propias"]
