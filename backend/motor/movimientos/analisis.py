"""Análisis de un paralelo: sus choques, con qué choca, por bloque, sus bloques y qué
cambió desde la fotografía. Funciones puras de PF_Delta (HANDOFF §4.6 y §4.9).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from motor.catalogo import normalizacion_de
from motor.constantes import etiqueta_bloque
from motor.formato import cortar_js, numero_js, orden_utf16_js, texto_js
from motor.metricas import bloques_de_alumno
from motor.movimientos.estado import bloques_de, sin_prototipo
from motor.objeto_js import (clave_js, cortar_lista_js, igual_estricto, indice_js, leer, ordenar_claves,
                              ordenar_numeros, ordenar_v8, verdadero)

NOMBRE_ACTIVIDAD = {"CATEDRA": "Cátedra", "AYUDANTIA": "Ayudantía", "TALLER": "Taller", "LABORATORIO": "Laboratorio"}


def _afectados(contexto: Mapping[str, Any], paralelo: str) -> list[int]:
    k = clave_js(paralelo)
    sin_prototipo(contexto["indice"], k, "paralelo")
    return contexto["indice"].get(k) or []


def _conteo(bloques: list[Any]) -> dict[str, int]:
    """``conteo[b] = (conteo[b] || 0) + 1`` con la clave de JS de cada bloque."""
    conteo: dict[str, int] = {}
    for b in bloques:
        k = clave_js(b)
        conteo[k] = conteo.get(k, 0) + 1
    return conteo


def _menor(x: str, y: str) -> bool:
    """``x < y`` de JS entre textos (unidades UTF-16)."""
    return orden_utf16_js(x) < orden_utf16_js(y)


def choques_del_paralelo(contexto: Mapping[str, Any], paralelo: str) -> dict[str, int]:
    """``{choques, alumnos}``: choques de sus inscritos en los bloques del paralelo.

    Un alumno con tres clases en un bloque del paralelo aporta 2. ``alumnos``: los que
    tienen alguno.

    Origen: PF_Todo.gs › pfChoquesDelParalelo_
    """
    bpp = contexto["bloquesPorParalelo"]
    del_paralelo = {clave_js(b) for b in bloques_de(bpp, paralelo)}
    choques = alumnos = 0
    for a in _afectados(contexto, paralelo):
        conteo = _conteo(bloques_de_alumno(indice_js(contexto["fotografia"], a) or [], bpp))
        suyos = sum(n - 1 for k, n in conteo.items() if k in del_paralelo and n > 1)
        if suyos > 0:
            choques += suyos
            alumnos += 1
    return {"choques": choques, "alumnos": alumnos}


def conflictos_del_paralelo(contexto: Mapping[str, Any], paralelo: str, limite: object = None) -> dict[str, Any]:
    """Con qué choca el paralelo: pares (otro paralelo, bloque) por cuántos inscritos los tienen.

    ``{filas: [{con, idBloque, alumnos, bloque, externo}], total}``. Orden: más alumnos,
    luego ``con`` (UTF-16) y luego ``idBloque``; hasta ``limite || 8`` filas. ``total``
    suma todos los pares (= ``choques_del_paralelo(...)["choques"]``). La clave del par es
    ``otro + "|" + bloque`` y se vuelve a partir con ``split("|")``, como el original
    (un paralelo con «|» se cortaría igual).

    Origen: PF_Todo.gs › pfConflictosDelParalelo_
    """
    bpp = contexto["bloquesPorParalelo"]
    del_paralelo = {clave_js(b) for b in bloques_de(bpp, paralelo)}
    pares: dict[str, int] = {}
    total = 0
    for a in _afectados(contexto, paralelo):
        suyos = indice_js(contexto["fotografia"], a)
        for otro in suyos if verdadero(suyos) else []:
            if igual_estricto(otro, paralelo):
                continue
            for b in bloques_de(bpp, otro):
                if clave_js(b) not in del_paralelo:
                    continue
                clave = texto_js(otro) + "|" + texto_js(b)
                pares[clave] = pares.get(clave, 0) + 1
                total += 1

    filas = []
    for c, n in pares.items():  # ninguna clave es un índice: lleva «|»
        partes = c.split("|")
        filas.append({"con": partes[0], "idBloque": numero_js(partes[1]), "alumnos": n})

    def comparar(x: dict[str, Any], y: dict[str, Any]) -> float:
        if y["alumnos"] != x["alumnos"]:
            return y["alumnos"] - x["alumnos"]
        if _menor(x["con"], y["con"]):
            return -1
        return 1 if _menor(y["con"], x["con"]) else x["idBloque"] - y["idBloque"]

    total_orden = not any(math.isnan(f["idBloque"]) for f in filas)
    filas = cortar_lista_js(ordenar_v8(filas, comparar, total=total_orden), limite if verdadero(limite) else 8)
    norm = normalizacion_de(contexto.get("catalogo"))  # el modo del catálogo (Sesión RC1b)
    for f in filas:
        f["idBloque"] = _entero(f["idBloque"])
        f["bloque"] = etiqueta_bloque(f["idBloque"])
        f["externo"] = norm.externo(f["con"])
    return {"filas": filas, "total": total}


def _entero(x: float) -> Any:
    """``Number("3")`` es 3: se devuelve ``int`` si es entero (los ids de bloque son ``int``)."""
    return int(x) if math.isfinite(x) and x.is_integer() else x


def choques_por_bloque(contexto: Mapping[str, Any], paralelo: str) -> dict[Any, dict[str, int]]:
    """``{idBloque: {choques, alumnos}}`` para cada bloque del paralelo.

    Un alumno cuenta en cada bloque donde choca. Las claves son los ids (``int``) en el
    orden de JS (de menor a mayor).

    Origen: PF_Todo.gs › pfChoquesPorBloque_
    """
    bpp = contexto["bloquesPorParalelo"]
    propios = bloques_de(bpp, paralelo)
    salida: dict[Any, dict[str, int]] = {}
    for b in propios:
        salida[b] = {"choques": 0, "alumnos": 0}
    for a in _afectados(contexto, paralelo):
        conteo = _conteo(bloques_de_alumno(indice_js(contexto["fotografia"], a) or [], bpp))
        for b in propios:
            n = conteo.get(clave_js(b), 0)
            if n > 1:
                salida[b]["choques"] += n - 1
                salida[b]["alumnos"] += 1
    return ordenar_claves(salida)


def conflictos_del_bloque(contexto: Mapping[str, Any], paralelo: str, id_bloque: object,
                          limite: object = None) -> dict[str, Any]:
    """Los choques de UN bloque del paralelo: ``{filas, total}``.

    Cada fila ``{con, bloque, idBloque, alumnos, externo, tambienEn}``; ``tambienEn``
    lista los otros bloques del paralelo donde choca con el mismo ``con``. Hasta
    ``limite || 8`` filas; ``total`` suma todas.

    Origen: PF_Todo.gs › pfConflictosDelBloque_
    """
    todos = conflictos_del_paralelo(contexto, paralelo, 100000)
    otros: dict[str, list[dict[str, Any]]] = {}
    for f in todos["filas"]:
        if igual_estricto(f["idBloque"], id_bloque):
            continue
        sin_prototipo(otros, f["con"], "paralelo")
        otros.setdefault(f["con"], []).append({"bloque": f["bloque"], "idBloque": f["idBloque"],
                                                "alumnos": f["alumnos"]})
    filas = []
    total = 0
    for g in todos["filas"]:
        if not igual_estricto(g["idBloque"], id_bloque):
            continue
        total += g["alumnos"]
        filas.append({"con": g["con"], "bloque": g["bloque"], "idBloque": g["idBloque"], "alumnos": g["alumnos"],
                      "externo": g["externo"], "tambienEn": otros.get(g["con"]) or []})
    return {"filas": cortar_lista_js(filas, limite if verdadero(limite) else 8), "total": total}


def _nombre_actividad(actividad: object) -> str:
    """``PF_NOMBRE_ACTIVIDAD[a] || (a ? a.charAt(0) + a.slice(1).toLowerCase() : "")``."""
    if not isinstance(actividad, str):
        if verdadero(actividad):
            raise NotImplementedError(f"actividad que no es texto: {actividad!r}")
        return ""
    sin_prototipo(NOMBRE_ACTIVIDAD, actividad, "actividad")
    if actividad in NOMBRE_ACTIVIDAD:
        return NOMBRE_ACTIVIDAD[actividad]
    return cortar_js(actividad, 0, 1) + cortar_js(actividad, 1).lower() if actividad else ""


def bloques_del_paralelo(contexto: Mapping[str, Any], paralelo: str, bloque_actual: object = None,
                         por_bloque: Mapping[Any, Any] | None = None) -> list[dict[str, Any]]:
    """Los bloques del paralelo en orden: ``[{idBloque, bloque, actividades, salas, actual,
    alumnosConChoque}]``, desde las entradas del catálogo (sin réplicas).

    Un bloque en dos salas (laboratorio dividido) es una sola fila con las dos salas.
    ``alumnosConChoque`` sale de ``por_bloque`` (``choques_por_bloque``) o es 0.
    ``actividad`` en mayúsculas sin tilde se nombra con la tabla; otra, con su primera
    letra y el resto en minúsculas (``str.lower``, que en casos raros de Unicode puede
    diferir de ``toLowerCase``).

    Origen: PF_Todo.gs › pfBloquesDelParalelo_
    """
    catalogo = contexto.get("catalogo")
    entradas = (catalogo.get("entradas") if verdadero(catalogo) else None) or []
    por_id: dict[Any, dict[str, Any]] = {}
    pb = por_bloque if verdadero(por_bloque) else {}
    for it in entradas:
        if not igual_estricto(it.get("paralelo"), paralelo) or verdadero(it.get("replica")):
            continue
        bloque = it.get("bloque")
        b = por_id.get(bloque)
        if b is None:
            choque = pb.get(bloque)
            alumnos = choque.get("alumnos") if verdadero(choque) else None
            b = por_id[bloque] = {"idBloque": bloque, "bloque": etiqueta_bloque(bloque), "actividades": [],
                                  "salas": [], "actual": igual_estricto(bloque, bloque_actual),
                                  "alumnosConChoque": alumnos if verdadero(alumnos) else 0}
        act = _nombre_actividad(it.get("actividad"))
        if act and act not in b["actividades"]:
            b["actividades"].append(act)
        sala = it.get("sala")
        if verdadero(sala) and not any(igual_estricto(sala, s) for s in b["salas"]):
            b["salas"].append(sala)
    lista = list(por_id.values())
    return ordenar_v8(lista, lambda x, y: x["idBloque"] - y["idBloque"],
                      total=not any(isinstance(x["idBloque"], float) and math.isnan(x["idBloque"]) for x in lista))


def cambios_desde_foto(bloques_foto: Mapping[str, Any] | None,
                       bloques_ahora: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    """Paralelos cuyo horario cambió desde que se generó la fotografía, o ``None`` si la
    fotografía no guardó sus bloques.

    ``[{paralelo, antes, ahora}]`` con solo los bloques que dejó y los que tomó, como
    etiquetas; ordenados por ``paralelo`` (UTF-16; el comparador ``a < b ? -1 : 1`` nunca
    da 0). Un paralelo que ya no está en ``bloques_ahora`` no aparece.

    Origen: PF_Todo.gs › pfCambiosDesdeFoto_
    """
    if not verdadero(bloques_foto):
        return None
    cambios = []
    for p in ordenar_claves(bloques_ahora):
        k = clave_js(p)
        sin_prototipo(bloques_foto, k, "paralelo")
        antes = ordenar_numeros(list(leer(bloques_foto, k) or []))
        ahora = ordenar_numeros(list(bloques_ahora[p] or []))
        if ",".join(texto_js(b) for b in antes) == ",".join(texto_js(b) for b in ahora):
            continue
        dejo = [b for b in antes if not any(igual_estricto(b, x) for x in ahora)]
        tomo = [b for b in ahora if not any(igual_estricto(b, x) for x in antes)]
        cambios.append({"paralelo": k, "antes": [etiqueta_bloque(b) for b in dejo],
                        "ahora": [etiqueta_bloque(b) for b in tomo]})
    return ordenar_v8(cambios, lambda a, b: -1 if _menor(a["paralelo"], b["paralelo"]) else 1,
                      total=len({orden_utf16_js(c["paralelo"]) for c in cambios}) == len(cambios))
