"""Choques más conflictivos de la fotografía (R-MET-05). Origen: PF_Todo.gs l. 2617-2662.

Se adelantó de ``diagnosticos.py`` (Sesión 12): solo la usa el resumen y su salida es
``choquesTop`` de G-06/G-07 (specs/resumen/SPEC.md). Cifras en alumnos simulados.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import NORMALIZACION_ANTIGUA, Normalizacion
from motor.constantes import etiqueta_bloque
from motor.fotografia.asignacion import _es_propia_o_falta
from motor.formato import numero_js, orden_utf16_js, texto_js
from motor.objeto_js import (PROTOTIPO, clave_js, cortar_lista_js, largo_valor_js, ordenar_claves, ordenar_v8,
                              recorrer_js, verdadero)

def _bloques(bloques_por_paralelo: Mapping[str, Any], p: object) -> list[Any]:
    """``bloquesPorParalelo[p] || []`` recorrido con ``length`` (``recorrer_js``)."""
    k = clave_js(p)
    _es_propia_o_falta(bloques_por_paralelo, k, "bloques del paralelo")
    v = bloques_por_paralelo.get(k)
    return recorrer_js(v) if verdadero(v) else []


def identicos_js(x: object, y: object) -> bool:
    """``x === y`` de JS para textos y números (``NaN`` nunca es idéntico; ``1`` y ``"1"`` no lo son)."""
    if isinstance(x, str) or isinstance(y, str):
        return isinstance(x, str) and isinstance(y, str) and x == y
    if isinstance(x, bool) or isinstance(y, bool):
        return type(x) is type(y) and x == y
    if isinstance(x, numbers.Real) and isinstance(y, numbers.Real):
        return numero_js(x) == numero_js(y)
    return x is y or (x is None and y is None)


def menor_js(x: object, y: object) -> bool:
    """``x < y`` de JS: dos textos por unidades UTF-16; si no, como números (``NaN`` da falso)."""
    if isinstance(x, str) and isinstance(y, str):
        return orden_utf16_js(x) < orden_utf16_js(y)
    return numero_js(x) < numero_js(y)


def _comparar_pares(p: Mapping[str, Any], q: Mapping[str, Any]) -> float:
    """``q.alumnos - p.alumnos || q.bloques.length - p.bloques.length || (a, luego b)``."""
    d = q["alumnos"] - p["alumnos"]
    if verdadero(d):
        return d
    d = len(q["bloques"]) - len(p["bloques"])
    if d:
        return d
    if menor_js(p["a"], q["a"]):
        return -1
    if menor_js(q["a"], p["a"]):
        return 1
    return -1 if menor_js(p["b"], q["b"]) else 1


def choques_principales(fotografia: Sequence[Any], bloques_por_paralelo: Mapping[str, Any],
                        limite: object, *,
                        normalizacion: Normalizacion = NORMALIZACION_ANTIGUA) -> list[dict[str, Any]]:
    """Pares de paralelos que caen en el mismo bloque, por cuántos alumnos los tienen a la vez.

    Un alumno con tres cursos en un bloque aporta a los tres pares. Un par que choca en
    varios bloques va en una fila con todos ellos; ``alumnos`` es el mayor. Se omiten
    los pares de dos cursos de servicio, así que ``servicio`` siempre es ``False``.
    Devuelve ``[{a, b, bloques: [{idBloque, alumnos, bloque}], alumnos, servicio}]``,
    hasta ``limite || 10`` pares.

    Rarezas que se reproducen (SPEC): la clave interna ``a|b|bloque`` se separa con
    ``split("|")``, así que un paralelo con «|» da otro par y un bloque ``NaN``; los
    bloques de cada alumno se recorren en el orden de ``for…in`` (índices enteros
    primero); un bloque que es clave de ``Object.prototype`` lanza ``TypeError``, como JS.

    ``normalizacion``: la del catálogo (``normalizacion_de``; Sesión RC1b), para saber qué
    paralelos son de servicio (``MAT1002-01`` en ``"v09"``). Por defecto, el modo antiguo.

    Origen: PF_Todo.gs › pfChoquesPrincipales_
    """
    pares: dict[str, int] = {}
    # La fotografía y sus filas se recorren con ``length``, como arreglos de JS: un
    # texto da filas de una unidad UTF-16 y un dict con ``length`` cuenta (R2-H4).
    for fila in recorrer_js(fotografia):  # null lanza TypeError, como JS
        ps = fila if verdadero(fila) else []
        if largo_valor_js(ps) < 2:
            continue
        en_bloque: dict[str, list[Any]] = {}
        for p in recorrer_js(ps):
            for b in _bloques(bloques_por_paralelo, p):
                k = clave_js(b)
                if k not in en_bloque and k in PROTOTIPO:
                    raise TypeError(f"enBloque[{k!r}].push is not a function")
                en_bloque.setdefault(k, []).append(p)
        for b, lista in ordenar_claves(en_bloque).items():
            if len(lista) < 2:
                continue
            lista = sorted(lista, key=orden_utf16_js)
            for x in range(len(lista)):
                for y in range(x + 1, len(lista)):
                    if identicos_js(lista[x], lista[y]):
                        continue
                    clave = texto_js(lista[x]) + "|" + texto_js(lista[y]) + "|" + b
                    pares[clave] = pares.get(clave, 0) + 1

    grupos: dict[str, dict[str, Any]] = {}
    for c, n in pares.items():
        t = c.split("|")
        k = t[0] + "|" + t[1]
        if k not in grupos:
            grupos[k] = {"a": t[0], "b": t[1], "bloques": [], "alumnos": 0}
        grupos[k]["bloques"].append({"idBloque": numero_js(t[2]), "alumnos": n})
        if n > grupos[k]["alumnos"]:
            grupos[k]["alumnos"] = n

    resultado = []
    for g in grupos.values():
        if normalizacion.externo(g["a"]) and normalizacion.externo(g["b"]):
            continue
        sin_nan = not any(math.isnan(x["idBloque"]) for x in g["bloques"])
        g["bloques"] = ordenar_v8(g["bloques"], lambda x, y: x["idBloque"] - y["idBloque"], total=sin_nan)
        for x in g["bloques"]:
            x["bloque"] = etiqueta_bloque(x["idBloque"])
        g["servicio"] = False
        resultado.append(g)
    # (a, b) son únicos (claves de grupos): el comparador es un orden total.
    resultado = ordenar_v8(resultado, _comparar_pares)
    return cortar_lista_js(resultado, limite if verdadero(limite) else 10)
