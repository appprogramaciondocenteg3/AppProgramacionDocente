"""Dónde está un paralelo en la grilla, para ir a él desde un enlace (HANDOFF §9.3).

Función pura de PF_Io (Sesión 13b2; specs/escenario-consultas/SPEC.md).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from motor.catalogo import construir_catalogo, normalizacion_de_config
from motor.catalogo.grilla import Grilla, celda
from motor.formato import numero_js
from motor.objeto_js import igual_estricto, verdadero


def _indice(x: float, largo: int) -> int | None:
    """``x`` como índice de una lista de ``largo`` elementos, o ``None`` (``undefined`` en JS)."""
    return int(x) if math.isfinite(x) and x.is_integer() and 0 <= x < largo else None


def _numero(x: object) -> Any:
    """``Number(x)``, entero si lo es."""
    n = numero_js(x)
    return int(n) if math.isfinite(n) and n.is_integer() else n


def ubicar_paralelo(datos: Grilla, config: Mapping[str, Any], p: Mapping[str, Any]) -> dict[str, Any] | None:
    """``{fila, columna}`` (base 1) de la celda Curso del paralelo, o ``None`` si ya no está.

    ``p`` = ``{paralelo, bloque?, fila?, columna?}`` (base 1). Prefiere la celda indicada si
    todavía lo contiene, luego la del bloque pedido y luego la primera. No mira réplicas.

    Origen: PF_Todo.gs › pfUbicarParalelo_
    """
    if verdadero(p.get("fila")) and verdadero(p.get("columna")):
        fila, columna = numero_js(p["fila"]), numero_js(p["columna"])
        i = _indice(fila - 1, len(datos))
        valores = (datos[i] if i is not None else None) or []
        j = _indice(columna - 1, len(valores))
        leido = normalizacion_de_config(config).paralelo_comparable(celda(valores, j) if j is not None else None)
        if igual_estricto(leido, p["paralelo"]):
            return {"fila": _numero(fila), "columna": _numero(columna)}
    pedido = p.get("bloque")
    bloque = None if pedido is None or pedido == "" else _numero(pedido)
    primera: dict[str, Any] | None = None
    for e in construir_catalogo(datos, config)["entradas"]:
        if e["paralelo"] != p["paralelo"] or e["replica"]:
            continue
        pos = {"fila": e["fila"] + 1, "columna": e["columna"] + 1}
        if bloque is not None and igual_estricto(e["bloque"], bloque):
            return pos
        primera = primera or pos
    return primera


__all__ = ["ubicar_paralelo"]
