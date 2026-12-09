"""La semana del horario: 5 días con 7 bloques cada uno.

Los ids de bloque son enteros 0–34: ``día · 7 + bloque`` (Lu 1 - 2 = 0, Vi 13 - 14 = 34).

Origen: PF_Todo.gs › constantes PF_DIAS_TEXTO, PF_BLOQUES_TEXTO, PF_TOTAL_DIAS, PF_BLOQUES_POR_DIA y
PF_TOTAL_BLOQUES (líneas 29–37).
"""

import re
from types import MappingProxyType
from typing import Final

from motor.dominio.normalizacion import ESPACIOS_JS, colapsar_espacios, texto

DIAS_TEXTO: Final = ("Lu", "Ma", "Mi", "Ju", "Vi")
BLOQUES_TEXTO: Final = ("1 - 2", "3 - 4", "5 - 6", "7 - 8", "9 - 10", "11 - 12", "13 - 14")
TOTAL_DIAS: Final = len(DIAS_TEXTO)
BLOQUES_POR_DIA: Final = len(BLOQUES_TEXTO)
TOTAL_BLOQUES: Final = TOTAL_DIAS * BLOQUES_POR_DIA

# Textos que acepta el código antiguo (PF_DIAS y PF_BLOQUES): días con mayúscula o minúscula y
# bloques con o sin espacios alrededor del guion.
_DIAS: Final = MappingProxyType(
    {**{d: i for i, d in enumerate(DIAS_TEXTO)}, **{d.lower(): i for i, d in enumerate(DIAS_TEXTO)}}
)
_BLOQUES: Final = MappingProxyType({
    **{b: i for i, b in enumerate(BLOQUES_TEXTO)},
    **{b.replace(" ", ""): i for i, b in enumerate(BLOQUES_TEXTO)},
})
_GUION: Final = re.compile(f"[{ESPACIOS_JS}]*-[{ESPACIOS_JS}]*")


def id_bloque(etiqueta: str | None) -> int | None:
    """«Ju 7 - 8» → 24. ``None`` si no se reconoce.

    Origen: PF_Todo.gs › pfIdsBloques_ (para una etiqueta)
    """
    t = texto(etiqueta)
    dia, bloque = t[:2], colapsar_espacios(texto(t[2:]))
    if dia not in _DIAS:
        return None
    if bloque not in _BLOQUES:
        bloque = _GUION.sub(" - ", bloque, count=1)
    if bloque not in _BLOQUES:
        return None
    return _DIAS[dia] * BLOQUES_POR_DIA + _BLOQUES[bloque]


def etiqueta_bloque(id_: int) -> str:
    """24 → «Ju 7 - 8». Origen: PF_Todo.gs › pfEtiquetaBloque_"""
    return DIAS_TEXTO[id_ // BLOQUES_POR_DIA] + " " + BLOQUES_TEXTO[id_ % BLOQUES_POR_DIA]
