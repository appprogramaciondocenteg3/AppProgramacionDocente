"""Todos los choques por par de paralelos de la fotografía (Sesión 13e, specs/consultas-interfaz).

Es la cuenta de ``resumen.choques.choques_principales`` (``pfChoquesPrincipales_``), sin el tope
de 10 pares y sin quitar los de dos cursos de servicio: esos van marcados con ``servicio``.
La portada no se toca; esta es nueva [PROP] y no reproduce sus rarezas de JS (un paralelo con
«|», claves del prototipo): recibe la fotografía y el catálogo ya armados por el motor.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import NORMALIZACION_ANTIGUA, Normalizacion
from motor.constantes import etiqueta_bloque
from motor.formato import orden_utf16_js


def choques_por_par(fotografia: Sequence[Sequence[str]], bloques_por_paralelo: Mapping[str, Sequence[int]], *,
                    normalizacion: Normalizacion = NORMALIZACION_ANTIGUA) -> list[dict[str, Any]]:
    """Pares de paralelos que algún alumno tiene en el mismo bloque, con cuántos alumnos.

    Devuelve ``[{a, b, alumnos, servicio, bloques: [{idBloque, bloque, alumnos}]}]`` con ``a``
    antes que ``b`` en unidades UTF-16. ``bloques`` va por id; ``alumnos`` del par es el mayor de
    sus bloques (como ``choquesTop``). ``servicio``: los dos paralelos son de servicio. Orden: más
    alumnos, más bloques, ``a`` y ``b``, el de ``choques_principales``. Cifras en alumnos simulados.
    ``normalizacion``: la del catálogo (``normalizacion_de``), para saber qué es de servicio.
    """
    cuenta: dict[tuple[str, str], dict[int, int]] = {}
    for paralelos in fotografia:
        if len(paralelos) < 2:
            continue
        en_bloque: dict[int, list[str]] = {}
        for p in paralelos:
            for b in bloques_por_paralelo.get(p) or ():
                en_bloque.setdefault(b, []).append(p)
        for b, lista in en_bloque.items():
            if len(lista) < 2:
                continue
            lista = sorted(lista, key=orden_utf16_js)
            for i in range(len(lista)):
                for j in range(i + 1, len(lista)):
                    if lista[i] == lista[j]:
                        continue
                    del_par = cuenta.setdefault((lista[i], lista[j]), {})
                    del_par[b] = del_par.get(b, 0) + 1
    salida = []
    for (a, b), por_bloque in cuenta.items():
        bloques = [{"idBloque": k, "bloque": etiqueta_bloque(k), "alumnos": n} for k, n in sorted(por_bloque.items())]
        salida.append({"a": a, "b": b, "alumnos": max(por_bloque.values()),
                       "servicio": normalizacion.externo(a) and normalizacion.externo(b), "bloques": bloques})
    salida.sort(key=lambda x: (-x["alumnos"], -len(x["bloques"]), orden_utf16_js(x["a"]), orden_utf16_js(x["b"])))
    return salida


__all__ = ["choques_por_par"]
