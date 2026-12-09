"""La semana del horario: 5 días con 7 bloques cada uno.

Los ids de bloque son enteros 0–34: ``día · 7 + bloque`` (Lu 1 - 2 = 0, Vi 13 - 14 = 34).

Origen: PF_Todo.gs › constantes PF_DIAS_TEXTO, PF_BLOQUES_TEXTO, PF_TOTAL_DIAS, PF_BLOQUES_POR_DIA y
PF_TOTAL_BLOQUES (líneas 29–37).
"""

from typing import Final

DIAS_TEXTO: Final = ("Lu", "Ma", "Mi", "Ju", "Vi")
BLOQUES_TEXTO: Final = ("1 - 2", "3 - 4", "5 - 6", "7 - 8", "9 - 10", "11 - 12", "13 - 14")
TOTAL_DIAS: Final = len(DIAS_TEXTO)
BLOQUES_POR_DIA: Final = len(BLOQUES_TEXTO)
TOTAL_BLOQUES: Final = TOTAL_DIAS * BLOQUES_POR_DIA
