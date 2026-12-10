"""Días y bloques de la grilla. Origen: PF_Todo.gs:28-37 (PF_DIAS … PF_TOTAL_BLOQUES).

Id de bloque = día·7 + bloque, de 0 (Lu 1 - 2) a 34 (Vi 13 - 14). Son tablas de solo
lectura: no las modifiques.
"""

from __future__ import annotations

from types import MappingProxyType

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
