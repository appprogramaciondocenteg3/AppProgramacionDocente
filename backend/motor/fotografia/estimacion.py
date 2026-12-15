"""Estimación de alumnos por paralelo, fila a fila de la hoja de cursos (R-GUA-04).

Con V-22 [CONF Ignacio 2026-12-10] la columna Est. ya no es necesaria y la app calcula
la estimación por su cuenta: ``redondear_js(ocupacion[p] / R)``, el mismo redondeo de
esta función. La forma «una fila por fila de CursosYProfes» se porta por paridad y
para exportar esa hoja (specs/fotografia/SPEC.md).
"""

from __future__ import annotations

import numbers
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import NORMALIZACION_ANTIGUA, Normalizacion, claves_texto
from motor.formato import numero_js, redondear_js
from motor.metricas.numeros import _dividir
from motor.objeto_js import leer, ordenar_claves, recorrer_js, verdadero


def _numero(x: object) -> float:
    """Operando numérico de JS (``x / R``, ``x > 0``)."""
    return x if isinstance(x, numbers.Real) and not isinstance(x, bool) else numero_js(x)


def _orden_utf16(s: str) -> bytes:
    """Clave de ``sort()`` sin comparador: unidades UTF-16, no puntos de código de Python."""
    return s.encode("utf-16-be", "surrogatepass")


def estimaciones_por_fila(paralelos_en_hoja: Sequence[object], ocupacion: Mapping[Any, Any],
                          replicas: object, *, normalizacion: Normalizacion = NORMALIZACION_ANTIGUA) -> dict[str, Any]:
    """Valor de la columna de estimación por fila de la hoja de cursos (sin el encabezado).

    ``[Math.round(ocupación / R)]`` si el paralelo normalizado de la fila es clave propia
    de ``ocupacion``; ``[""]`` si no. ``conDato`` cuenta las filas con valor y ``fuera``
    lista, ordenados como ``sort()`` de JS, los paralelos con ocupación > 0 que no
    aparecen en la hoja. ``replicas`` falso vale 1. Si ``ocupacion`` tiene la clave propia
    ``hasOwnProperty``, la primera fila con paralelo lanza ``TypeError``, como en JS.

    ``normalizacion``: la del catálogo (``normalizacion_de``; Sesión RC1b), para leer los
    paralelos de la hoja con el modo que dio las claves de ``ocupacion``; una celda inválida
    en ``"v09"`` no es ningún paralelo. Por defecto, el modo antiguo.

    Ejemplo (runTestsPF): ``ICD1341-1`` con 580 alumnos simulados y R = 20 → ``[29]``.

    Origen: PF_Todo.gs › pfEstimacionesPorFila_
    """
    r = replicas if verdadero(replicas) else 1
    ocupacion = dict(ocupacion)
    claves_texto(ocupacion)  # 5 y "5" a la vez lanzan ValueError (en JS son una clave)
    ocupacion = ordenar_claves(ocupacion)
    usados: dict[str, bool] = {}
    valores: list[list[Any]] = []
    con_dato = 0
    for celda in recorrer_js(paralelos_en_hoja):  # con length: también un dict «array-like»
        p = normalizacion.paralelo_comparable(celda)
        if p and "hasOwnProperty" in ocupacion:  # una clave propia tapa el método (revisión, H5)
            raise TypeError("ocupacion.hasOwnProperty is not a function")
        if p and p in ocupacion:  # hasOwnProperty: sin el prototipo
            valores.append([redondear_js(_dividir(_numero(ocupacion[p]), _numero(r)))])
            usados[p] = True
            con_dato += 1
        else:
            valores.append([""])
    # usados[p] sí hereda del prototipo: un paralelo "constructor" nunca entra en fuera.
    fuera = [p for p, v in ocupacion.items() if not verdadero(leer(usados, p)) and _numero(v) > 0]
    return {"valores": valores, "conDato": con_dato, "fuera": sorted(fuera, key=_orden_utf16)}

