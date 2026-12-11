"""Choques más conflictivos de la fotografía (R-MET-05). Origen: PF_Todo.gs l. 2617-2662.

Se adelantó de ``diagnosticos.py`` (Sesión 12): solo la usa el resumen y su salida es
``choquesTop`` de G-06/G-07 (specs/resumen/SPEC.md). Cifras en alumnos simulados.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import es_externo
from motor.constantes import etiqueta_bloque
from motor.fotografia.asignacion import _elementos, _es_propia_o_falta
from motor.formato import numero_js, orden_utf16_js, texto_js
from motor.objeto_js import PROTOTIPO, clave_js, cortar_lista_js, ordenar_claves, ordenar_v8, verdadero

_MAX_LARGO = 2**32


def _largo(x: object) -> float:
    """``x.length`` como número: una lista o un texto (UTF-16), su largo; un dict, su
    clave ``"length"`` pasada por ``Number()``; otro valor, ``NaN`` (undefined).
    ``null.length`` lanza, como JS (segunda revisión, R2-H4)."""
    if x is None:
        raise TypeError("Cannot read properties of null (reading 'length')")
    if isinstance(x, (list, tuple, str)):
        return len(_elementos(x))
    if isinstance(x, Mapping):
        claves = {clave_js(k): v for k, v in x.items()}
        return numero_js(claves["length"]) if "length" in claves else math.nan
    return math.nan


def _arreglo(x: object) -> list[Any]:
    """``for (k = 0; k < x.length; k++) x[k]``, también con un dict «array-like».

    Un dict con ``length`` da sus claves ``"0"``, ``"1"``… mientras ``k < length`` (``"3"``
    da 3 elementos; 2,5 da 3; ``NaN`` ninguno). Un índice que falta sería ``undefined``,
    que el motor no representa: lanza ``NotImplementedError`` (inalcanzable). R2-H4.
    """
    if not isinstance(x, Mapping):
        return _elementos(x) if x is not None else []
    n = _largo(x)
    if not n > 0:
        return []
    if n > _MAX_LARGO:
        raise NotImplementedError(f"array-like con length {n!r}")
    claves = {clave_js(k): v for k, v in x.items()}
    cuenta = math.ceil(n)
    if any(str(k) not in claves for k in range(cuenta)):
        raise NotImplementedError("array-like con huecos (undefined)")
    return [claves[str(k)] for k in range(cuenta)]


def _bloques(bloques_por_paralelo: Mapping[str, Any], p: object) -> list[Any]:
    """``bloquesPorParalelo[p] || []`` recorrido con ``length`` (``_arreglo``)."""
    k = clave_js(p)
    _es_propia_o_falta(bloques_por_paralelo, k, "bloques del paralelo")
    v = bloques_por_paralelo.get(k)
    return _arreglo(v) if verdadero(v) else []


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


def _sin_null(x: object) -> object:
    """``fotografia.length`` con ``null`` lanza en JS."""
    if x is None:
        raise TypeError("Cannot read properties of null (reading 'length')")
    return x


def choques_principales(fotografia: Sequence[Any], bloques_por_paralelo: Mapping[str, Any],
                        limite: object) -> list[dict[str, Any]]:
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

    Origen: PF_Todo.gs › pfChoquesPrincipales_
    """
    pares: dict[str, int] = {}
    # La fotografía y sus filas se recorren con ``length``, como arreglos de JS: un
    # texto da filas de una unidad UTF-16 y un dict con ``length`` cuenta (R2-H4).
    for fila in _arreglo(_sin_null(fotografia)):
        ps = fila if verdadero(fila) else []
        if _largo(ps) < 2:
            continue
        en_bloque: dict[str, list[Any]] = {}
        for p in _arreglo(ps):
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
        if es_externo(g["a"]) and es_externo(g["b"]):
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
