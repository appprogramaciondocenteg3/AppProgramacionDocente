"""Lo que cambió entre la grilla cargada y la de ahora, para el paquete de «Guardar» (R-GUA).

Sesión 12 [PROP]: ``celdasCambiadas`` y ``marcasA3Cambiadas`` arman parte del paquete
que ``guardar()`` envía al servidor; la Sesión 13 lo lleva a la API (R-GUA-02…05).
specs/diagnosticos-exportar/SPEC.md.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import es_marca_a3, texto
from motor.catalogo.grilla import celda
from motor.cambios.grilla import fila_js
from motor.objeto_js import verdadero

_CAP = re.compile(r"cap", re.IGNORECASE | re.ASCII)


def _fila_obligatoria(grilla: Sequence[Any], f: int, que: str) -> Sequence[Any]:
    """``grilla[f][c]`` de JS: si la fila no existe, ``TypeError`` como en JS."""
    fila = fila_js(grilla, f)
    if fila is None:
        raise TypeError(f"Cannot read properties of undefined ({que}, fila {f})")
    return fila


def celdas_cambiadas(grilla_original: Sequence[Any], grilla: Sequence[Any],
                     catalogo: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Celdas Curso y Actividad que cambiaron, por sala y fila desde la 3:
    ``[{fila, columna, antes: [curso, actividad], despues: [...]}]`` con fila y columna en
    base 1 (las de la hoja). Una fila que falta en una de las dos grillas lanza ``TypeError``.

    Origen: PF_App.html › celdasCambiadas
    """
    out = []
    for f in range(2, len(grilla)):
        for c in catalogo["columnasDeSala"]:
            fo = _fila_obligatoria(grilla_original, f, "grilla cargada")
            fa = _fila_obligatoria(grilla, f, "grilla")
            a = [texto(celda(fo, c)), texto(celda(fo, c + 1))]
            b = [texto(celda(fa, c)), texto(celda(fa, c + 1))]
            if a[0] != b[0] or a[1] != b[1]:
                out.append({"fila": f + 1, "columna": c + 1, "antes": a, "despues": b})
    return out


def marcas_a3_cambiadas(grilla_original: Sequence[Any], grilla: Sequence[Any], catalogo: Mapping[str, Any],
                        salas_info: Mapping[int, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Marcas A3 que cambiaron (con clase en la celda): ``[{fila, columna, marcar,
    restaurar}]`` en base 1. Al quitar una marca, ``restaurar`` es ``"formula"`` si la fila
    1 tiene el nombre de la sala (en alguna de sus 5 columnas, sin contar «cap…»); si no
    (PISCIS), el tipo de la sala de ``salas_info`` (el de la grilla cargada).

    Origen: PF_App.html › marcasA3Cambiadas
    """
    out = []
    fila1 = fila_js(grilla_original, 0) or []
    for f in range(2, len(grilla)):
        fo = fila_js(grilla_original, f) or []
        for c in catalogo["columnasDeSala"]:
            antes = es_marca_a3(celda(fo, c + 3)) and texto(celda(fo, c))
            ahora = es_marca_a3(celda(fila_js(grilla, f) or [], c + 3)) and texto(
                celda(_fila_obligatoria(grilla, f, "grilla"), c))
            if bool(antes) == bool(ahora):
                continue
            tiene_nombre = any((t := texto(celda(fila1, c + d))) and not _CAP.match(t) for d in range(5))
            tipo = salas_info.get(c, {}).get("tipo")
            out.append({"fila": f + 1, "columna": c + 1, "marcar": bool(ahora),
                        "restaurar": "formula" if tiene_nombre else (tipo if verdadero(tipo) else "")})
    return out


__all__ = ["celdas_cambiadas", "marcas_a3_cambiadas"]
