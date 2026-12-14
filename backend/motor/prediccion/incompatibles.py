"""Ramos que no se pueden tomar juntos: chocan con cualquier combinación de paralelos.

El original guarda la tabla en variables globales (``PRED_INCOMPATIBLES``,
``PRED_INCOMPAT_PARES``, ``PRED_INCOMPAT_SALTADOS``); aquí vive en un objeto
``Incompatibles`` que crea quien corre la predicción y pasa a la simulación.

Origen: Prediccion.gs › PRED_INCOMPAT, prepararIncompatibles_, paresIncompatibles_
y chocaConTomados_ (l. 698-806).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from motor.formato import ESPACIO_JS, orden_utf16_js, recortar_js, texto_js
from motor.objeto_js import verdadero

_BLOQUE = re.compile(r"(Lu|Ma|Mi|Ju|Vi) ")
_ESPACIOS = re.compile(ESPACIO_JS + "+")


@dataclass
class Incompatibles:
    """Tabla de incompatibles de una corrida.

    - ``mapa``: sigla → siglas con las que choca siempre (dict usado como conjunto ordenado).
    - ``pares``: ``[{a, b, bloques}]`` para el resumen (14b).
    - ``saltados``: ``"postergada|por cuál"`` → veces, en todas las réplicas. Lo suma
      ``choca_con_tomados``.
    """

    mapa: dict[str, dict[str, None]] = field(default_factory=dict)
    pares: list[dict[str, Any]] = field(default_factory=list)
    saltados: dict[str, int] = field(default_factory=dict)


def _texto_celda(v: object) -> str:
    """``String(v || '').trim()``."""
    return recortar_js(texto_js(v)) if verdadero(v) else ""


def _celda(fila: Sequence[Any], i: int) -> Any:
    return fila[i] if 0 <= i < len(fila) else None


def pares_incompatibles(datos: Sequence[Sequence[Any]], solo_servicio: object) -> list[dict[str, Any]]:
    """De la grilla de HorariosYSalas, los pares de asignaturas que chocan con cualquier
    combinación de sus paralelos, con los bloques donde chocan.

    Las salas son las columnas cuyo título en la fila 2 es «Curso»; un bloque es una fila
    con clave «Lu …» a «Vi …». «FIS2120-XX» es FIS2120; «FIN100-14-2» es FIN100-14.
    Con ``solo_servicio``, solo asignaturas con todos sus paralelos en ``-XX``.

    Origen: Prediccion.gs › paresIncompatibles_
    """
    enc = [_texto_celda(t).upper() for t in (datos[1] if len(datos) > 1 and verdadero(datos[1]) else [])]
    salas = [c for c, t in enumerate(enc) if t == "CURSO"]

    bloques: dict[str, dict[str, None]] = {}     # paralelo → bloques
    paralelos: dict[str, dict[str, None]] = {}   # asignatura → paralelos
    for fila in datos[2:]:
        clave = _texto_celda(_celda(fila, 0))
        if not _BLOQUE.match(clave):
            continue
        for c in salas:
            cod = _ESPACIOS.sub("", _texto_celda(_celda(fila, c)).upper())
            guion = cod.rfind("-")
            if guion <= 0:
                continue  # reservas y textos sueltos
            asig = cod[:guion]
            bloques.setdefault(cod, {})[clave] = None
            paralelos.setdefault(asig, {})[cod] = None

    candidatas = sorted(
        (a for a in paralelos
         if not verdadero(solo_servicio) or all(p.endswith("-XX") for p in paralelos[a])),
        key=orden_utf16_js,
    )
    pares: list[dict[str, Any]] = []
    for i, a in enumerate(candidatas):
        for b in candidatas[i + 1:]:
            siempre = True
            donde: dict[str, None] = {}
            for p in paralelos[a]:
                for q in paralelos[b]:
                    comunes = [x for x in bloques[p] if x in bloques[q]]
                    if not comunes:
                        siempre = False
                    for x in comunes:
                        donde[x] = None
            if siempre:
                pares.append({"a": a, "b": b, "bloques": list(donde)})
    return pares


def preparar_incompatibles(grilla: Sequence[Sequence[Any]] | None, activo: bool = True,
                           solo_servicio: bool = True,
                           extra: Iterable[Sequence[str]] = ()) -> Incompatibles:
    """La tabla de incompatibles de una corrida, desde la grilla de HorariosYSalas.

    ``activo``, ``solo_servicio`` y ``extra`` son ``PRED_INCOMPAT`` (por defecto, como el
    original: activo, solo servicio y sin pares a mano). Con ``activo`` y sin grilla lanza
    ``ValueError`` con el texto del original.

    Origen: Prediccion.gs › prepararIncompatibles_
    """
    inc = Incompatibles()
    if not activo:
        return inc
    if grilla is None:
        raise ValueError('No encuentro la hoja "HorariosYSalas" para revisar los ramos que chocan.')
    pares = pares_incompatibles(grilla, solo_servicio)
    for a, b in extra:
        if not any((p["a"] == a and p["b"] == b) or (p["a"] == b and p["b"] == a) for p in pares):
            pares.append({"a": a, "b": b, "bloques": ["(a mano)"]})
    for p in pares:
        inc.mapa.setdefault(p["a"], {})
        inc.mapa.setdefault(p["b"], {})
        inc.mapa[p["a"]][p["b"]] = None
        inc.mapa[p["b"]][p["a"]] = None
    inc.pares = pares
    return inc


def choca_con_tomados(sigla: str, tomados: Sequence[str], inc: Incompatibles) -> bool:
    """¿La sigla choca siempre con alguna ya tomada? Si sí, cuenta la postergación.

    Origen: Prediccion.gs › chocaConTomados_
    """
    con = inc.mapa.get(sigla)
    if not con:
        return False
    for t in tomados:
        if t in con:
            k = sigla + "|" + t
            inc.saltados[k] = inc.saltados.get(k, 0) + 1
            return True
    return False
