"""Días y bloques de la grilla. Origen: PF_Todo.gs:28-37 (PF_DIAS … PF_TOTAL_BLOQUES).

Id de bloque = día·7 + bloque, de 0 (Lu 1 - 2) a 34 (Vi 13 - 14). Son tablas de solo
lectura: no las modifiques.
"""

from __future__ import annotations

import math
from types import MappingProxyType

from motor.formato import numero_js

# Acepta "Lu" y "lu", pero no "LU" [OBS].
DIAS = MappingProxyType({
    "Lu": 0, "Ma": 1, "Mi": 2, "Ju": 3, "Vi": 4,
    "lu": 0, "ma": 1, "mi": 2, "ju": 3, "vi": 4,
})
DIAS_TEXTO = ("Lu", "Ma", "Mi", "Ju", "Vi")

# Acepta "1 - 2" y "1-2", pero no "1 -2" [OBS].
BLOQUES = MappingProxyType({
    "1 - 2": 0, "3 - 4": 1, "5 - 6": 2, "7 - 8": 3, "9 - 10": 4, "11 - 12": 5, "13 - 14": 6,
    "1-2": 0, "3-4": 1, "5-6": 2, "7-8": 3, "9-10": 4, "11-12": 5, "13-14": 6,
})
BLOQUES_TEXTO = ("1 - 2", "3 - 4", "5 - 6", "7 - 8", "9 - 10", "11 - 12", "13 - 14")

TOTAL_DIAS = 5
BLOQUES_POR_DIA = 7
TOTAL_BLOQUES = TOTAL_DIAS * BLOQUES_POR_DIA


def etiqueta_bloque(id_bloque: object) -> str:
    """«Lu 3 - 4» para el id 1: ``PF_DIAS_TEXTO[floor(id / 7)] + " " + PF_BLOQUES_TEXTO[id % 7]``.

    Como en JS, un índice que no está en la tabla (fuera de rango, decimal, ``NaN``)
    se escribe «undefined»: ``NaN`` → «undefined undefined», 35 → «undefined 1 - 2»,
    −1 → «undefined undefined» (``-1 % 7`` es −1 en JS), 1,5 → «Lu undefined». El id
    pasa por ``Number()``: ``"3"`` → «Lu 7 - 8», ``None`` → «Lu 1 - 2».

    Origen: PF_Todo.gs › pfEtiquetaBloque_
    """
    n = numero_js(id_bloque)
    if math.isfinite(n):
        dia: float = math.floor(n / BLOQUES_POR_DIA)
        bloque = math.fmod(n, BLOQUES_POR_DIA)  # signo del dividendo, como % de JS
    else:
        dia = bloque = math.nan
    return _en_tabla(DIAS_TEXTO, dia) + " " + _en_tabla(BLOQUES_TEXTO, bloque)


def _en_tabla(tabla: tuple[str, ...], i: float) -> str:
    """``tabla[i]`` de JS: solo un índice entero dentro de la tabla; si no, «undefined»."""
    if math.isfinite(i) and float(i).is_integer() and 0 <= i < len(tabla):
        return tabla[int(i)]
    return "undefined"
