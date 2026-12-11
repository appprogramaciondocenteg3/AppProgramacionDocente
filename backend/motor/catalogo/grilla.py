"""Catálogo, grilla: forma de la matriz bloque × sala y etiquetas de bloque.

HANDOFF §4.1 R-CAT-01. La grilla es la matriz de valores de HorariosYSalas: una lista
por fila, que puede ser corta o ``None``. Fila 1 (índice 0): salas y capacidad.
Fila 2 (índice 1): encabezados. Cada sala ocupa 5 columnas desde la D (índice 3):
``Curso | Actividad | Profesores | Sala | Est.``
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from motor.catalogo.normalizacion import texto
from motor.constantes import BLOQUES, BLOQUES_POR_DIA, DIAS
from motor.formato import ESPACIO_JS, colapsar_espacios_js, cortar_js, largo_js
from motor.objeto_js import PROTOTIPO, en_objeto, ordenar_claves

Grilla = Sequence[Sequence[Any] | None]

_PRIMERA_SALA = 3
_ANCHO_SALA = 5
_GUION = re.compile(ESPACIO_JS + "*-" + ESPACIO_JS + "*")
_LETRAS = re.compile(r"[A-Z]{1,3}")


def fila_de(datos: Grilla, i: int) -> Sequence[Any]:
    """``datos[i] || []``."""
    fila = datos[i] if 0 <= i < len(datos) else None
    return fila or []


def celda(fila: Sequence[Any], c: int) -> Any:
    """``fila[c]``: ``None`` fuera de rango (undefined)."""
    return fila[c] if 0 <= c < len(fila) else None


def id_bloque(dia: str, bloque: str) -> int | str:
    """``PF_DIAS[dia] * 7 + PF_BLOQUES[bloque]``, con ``dia`` y ``bloque`` ya validados.

    Si ``bloque`` es una clave del prototipo (``constructor``), JS suma un número y
    una función: el id es un texto (``"0function Object() { [native code] }"``) [OBS, P-01].
    """
    base = DIAS[dia] * BLOQUES_POR_DIA
    if bloque in BLOQUES:
        return base + BLOQUES[bloque]
    return str(base) + PROTOTIPO[bloque]


def bloque_valido(bloque: str) -> bool:
    """``bloque in PF_BLOQUES`` (incluye las claves del prototipo)."""
    return en_objeto(bloque, BLOQUES)


def columnas_de_sala(datos: Grilla) -> list[int]:
    """Columna (0-based) de la celda Curso de cada sala.

    Desde la D, de 5 en 5, mientras la fila 2 diga «Curso» (sin distinguir mayúsculas).
    El primer bloque que no lo dice corta la lectura, en silencio [OBS, R-CAT-01].

    Origen: PF_Todo.gs › pfColumnasDeSala_
    """
    encabezado = fila_de(datos, 1)
    columnas: list[int] = []
    for c in range(_PRIMERA_SALA, len(encabezado), _ANCHO_SALA):
        if texto(encabezado[c]).upper() != "CURSO":
            break
        columnas.append(c)
    return columnas


def validar_columnas(datos: Grilla) -> list[str]:
    """Avisos si la grilla no respeta las 5 columnas por sala; vacío si la forma es la esperada.

    Origen: PF_Todo.gs › pfValidarColumnas_
    """
    encabezado = fila_de(datos, 1)
    columnas = columnas_de_sala(datos)
    avisos: list[str] = []
    sueltas = [
        letra_columna(c)
        for c in range(_PRIMERA_SALA, len(encabezado))
        if texto(encabezado[c]).upper() == "CURSO" and c not in columnas
    ]
    if sueltas:
        avisos.append(
            "Hay columnas 'Curso' fuera del paso de cinco (" + ", ".join(sueltas)
            + "): a alguna sala anterior le falta o le sobra una columna, y esas salas no se leyeron."
        )
    for c in columnas:
        act = texto(celda(encabezado, c + 1)).upper()
        if act and act != "ACTIVIDAD":
            avisos.append(
                "La sala en la columna " + letra_columna(c) + " no tiene 'Actividad' en su segunda columna."
            )
    return avisos


def numero_columna(letras: object) -> int:
    """Letras de columna → número 1-based: ``A`` → 1, ``AA`` → 27; 0 si no son 1 a 3 letras.

    ``pfTexto_`` y ``toUpperCase`` primero (como JS: «ß» → «SS»).

    Origen: PF_Todo.gs › pfNumeroColumna_ (Sesión 12: la usa ``exportar.columnas_resumen``)
    """
    t = texto(letras).upper()
    if not _LETRAS.fullmatch(t):
        return 0
    n = 0
    for ch in t:
        n = n * 26 + (ord(ch) - 64)
    return n


def letra_columna(indice: int) -> str:
    """Índice 0-based → letra de columna: 0 → ``A``, 26 → ``AA``. Solo para mensajes.

    Origen: PF_Todo.gs › pfLetraColumna_
    """
    s = ""
    n = indice + 1
    while n > 0:
        r = (n - 1) % 26
        s = chr(65 + r) + s
        n = (n - 1) // 26
    return s


def ids_bloques(etiquetas: object) -> dict[int | str, bool]:
    """Etiquetas de bloque → ``{id: True}``: ``["Ju 7 - 8"]`` → ``{24: True}``.

    Ignora lo que no reconoce. Acepta ``Ju 7-8`` y ``Ju 7 -8`` (solo el primer guion
    se normaliza). Claves en el orden de JS: ids ascendentes [OBS].

    Origen: PF_Todo.gs › pfIdsBloques_
    """
    ids: dict[int | str, bool] = {}
    # ``(etiquetas || []).length``: solo una lista o un texto tienen largo. Un objeto,
    # un número o un bool no recorren nada (revisión de la Sesión 5, H2).
    if isinstance(etiquetas, str):
        lista: Sequence[Any] = [cortar_js(etiquetas, i, i + 1) for i in range(largo_js(etiquetas))]
    elif isinstance(etiquetas, (list, tuple)):
        lista = etiquetas
    else:
        lista = []
    for etiqueta in lista:
        t = texto(etiqueta)
        dia = cortar_js(t, 0, 2)
        bloque = colapsar_espacios_js(texto(cortar_js(t, 2)))
        if dia not in DIAS:  # 2 caracteres: nunca es una clave del prototipo
            continue
        if not bloque_valido(bloque):
            bloque = _GUION.sub(" - ", bloque, count=1)
        if bloque_valido(bloque):
            ids[id_bloque(dia, bloque)] = True
    return ordenar_claves(ids)
