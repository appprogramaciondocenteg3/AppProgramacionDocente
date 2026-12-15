"""Sugerencias de destino para un paralelo (R-MOV-01, R-MOV-04 y R-MOV-05, HANDOFF §5.4).

Modo antiguo: todos los conflictos son avisos (V-07 antes [OBS]) y solo mandan el orden.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import ids_bloques, normalizacion_de
from motor.constantes import TOTAL_BLOQUES, etiqueta_bloque
from motor.movimientos.aplicar import aplicar_movimiento
from motor.movimientos.estado import bloques_de, id_numerico
from motor.movimientos.incremental import preparar_movimiento
from motor.objeto_js import cortar_lista_js, igual_estricto, ordenar_v8, verdadero
from motor.recursos import conflictos

Sugerencia = dict[str, Any]

TEXTO_PROTEGIDA = " es clave protegida de la Escuela"
_DELTAS = ("deltaAlumnosConChoque", "deltaVentanaCruda", "deltaChoques")


def _resta(a: Any, b: Any) -> float:
    """``a - b`` de JS con números o undefined (``None``): undefined da ``NaN``."""
    if a is None or b is None:
        return math.nan
    return a - b


def _distintos(a: Any, b: Any) -> bool:
    """``a !== b`` entre números o undefined (``None``)."""
    if a is None or b is None:
        return not (a is None and b is None)
    return not igual_estricto(a, b)


def comparar_sugerencias(a: Mapping[str, Any], b: Mapping[str, Any]) -> float:
    """Orden de R-MOV-05: sin conflictos antes; luego menos ``deltaAlumnosConChoque``,
    menos ``deltaVentanaCruda`` y menos ``deltaChoques``.

    Devuelve lo mismo que el comparador de JS (``NaN`` si una cifra lo es o falta).

    Origen: PF_Todo.gs › pfCompararSugerencias_
    """
    ka = 1 if len(a.get("conflictos") or []) else 0
    kb = 1 if len(b.get("conflictos") or []) else 0
    if ka != kb:
        return ka - kb
    for campo in _DELTAS[:2]:
        if _distintos(a.get(campo), b.get(campo)):
            return _resta(a.get(campo), b.get(campo))
    return _resta(a.get("deltaChoques"), b.get("deltaChoques"))


def _es_orden(lista: Sequence[Mapping[str, Any]]) -> bool:
    """El comparador es un orden consistente si ninguna cifra es ``NaN`` ni falta."""
    for s in lista:
        for campo in _DELTAS:
            v = s.get(campo)
            if not isinstance(v, numbers.Real) or isinstance(v, bool) or math.isnan(v):
                return False
    return True


def ordenar_sugerencias(lista: Sequence[Sugerencia]) -> list[Sugerencia]:
    """``lista.sort(pfCompararSugerencias_)`` de V8 (estable; con ``NaN``, el algoritmo de V8 14.6, H8)."""
    return ordenar_v8(lista, comparar_sugerencias, total=_es_orden(lista))


def sugerencia_mejora(s: Mapping[str, Any]) -> bool:
    """Mejora si deja menos alumnos con choque, o los mismos con menos choques.

    Origen: PF_Todo.gs › pfSugerenciaMejora_
    """
    d = s.get("deltaAlumnosConChoque")
    c = s.get("deltaChoques")
    return (d is not None and d < 0) or (d is not None and igual_estricto(d, 0) and c is not None and c < 0)


def sugerencias(estado: Mapping[str, Any], contexto: Mapping[str, Any], paralelo: str, bloque_desde: object,
                limite: object = None, opciones: Mapping[str, Any] | None = None) -> list[Sugerencia]:
    """Los destinos posibles de ``paralelo`` desde ``bloque_desde``, ordenados, hasta ``limite || 10``.

    Recorre los bloques 0…34 salvo el origen y los que el paralelo ya tiene (``===``);
    cada uno es el ``resumen`` de ``aplicar_movimiento`` con ``conflictos``: los de
    ``recursos.conflictos`` (si el contexto tiene recursos) y, al final, «{bloque} es
    clave protegida de la Escuela» si el destino está en ``config["bloquesProtegidos"]``
    (la clave de configuración se llama así, no ``clavesProtegidas``). Todo es aviso
    (modo antiguo): lo que tiene algún conflicto va al final del orden.

    ``opciones``: ``reubicar`` y ``profesorSupuesto``. Una sola preparación para todos
    los destinos; cada destino arma su propio ``mulberry32`` (reubicando). Los ids son
    números: ``bloque_desde`` como texto lanza ``TypeError`` (en JS no encontraría el
    origen ni sus conflictos).

    Origen: PF_Todo.gs › pfSugerencias_
    """
    id_numerico(bloque_desde, "bloque_desde")
    op = opciones if verdadero(opciones) else {}
    supuesto = op.get("profesorSupuesto")
    mov_op = {"reubicar": verdadero(op.get("reubicar")),
              "prep": preparar_movimiento(contexto, paralelo, bloque_desde)}
    config = contexto.get("config")
    protegidos = ids_bloques((config if verdadero(config) else {}).get("bloquesProtegidos"))
    recursos = contexto.get("recursos")
    salida: list[Sugerencia] = []
    for destino in range(TOTAL_BLOQUES):
        if igual_estricto(destino, bloque_desde):
            continue
        actuales = bloques_de(contexto["bloquesPorParalelo"], paralelo)
        if any(igual_estricto(b, destino) for b in actuales):
            continue
        r = aplicar_movimiento(estado, contexto, paralelo, bloque_desde, destino, mov_op)
        avisos = conflictos(recursos, paralelo, bloque_desde, destino, supuesto) if verdadero(recursos) else []
        if verdadero(protegidos.get(destino)):
            avisos.append(etiqueta_bloque(destino) + TEXTO_PROTEGIDA)
        r["resumen"]["conflictos"] = avisos
        salida.append(r["resumen"])
    return cortar_lista_js(ordenar_sugerencias(salida), limite if verdadero(limite) else 10)


def mejor_destino(estado: Mapping[str, Any], contexto: Mapping[str, Any], paralelo: str,
                  opciones: Mapping[str, Any] | None = None) -> Sugerencia | None:
    """El mejor destino mirando cada bloque del paralelo como origen, o ``None``.

    ``None`` si el paralelo es externo o si ningún primer destino mejora
    (``sugerencia_mejora``) sin conflictos. Entre orígenes gana el primero salvo que otro
    sea estrictamente menor según ``comparar_sugerencias``.

    Origen: PF_Todo.gs › pfMejorDestino_
    """
    if normalizacion_de(contexto.get("catalogo")).externo(paralelo):  # modo del catálogo (Sesión RC1b)
        return None
    mejor: Sugerencia | None = None
    for b in bloques_de(contexto["bloquesPorParalelo"], paralelo):
        s = sugerencias(estado, contexto, paralelo, b, 1, opciones)
        if not s or s[0]["conflictos"] or not sugerencia_mejora(s[0]):
            continue
        if mejor is None or comparar_sugerencias(s[0], mejor) < 0:
            mejor = s[0]
    return mejor
