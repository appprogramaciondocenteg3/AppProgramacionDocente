"""Piezas comunes de los movimientos: índice inverso, copia del estado, histogramas,
bloques tras mover y el contexto. HANDOFF §4.6 y §5.4; specs/movimientos/SPEC.md.

Convención de claves (SPEC catalogo-grilla): los dicts que en JS son objetos indexados
por paralelo o por cifra (índice, histogramas, ocupación) tienen claves de texto
(``clave_js``); los ids de bloque son ``int``.
"""

from __future__ import annotations

import numbers
from collections.abc import Mapping, MutableMapping, Sequence
from typing import Any

from motor.catalogo import ocupacion_desde_fotografia
from motor.config import config_por_defecto
from motor.fotografia import clave_rapida
from motor.objeto_js import PROTOTIPO, clave_js, igual_estricto, ordenar_claves, ordenar_numeros, verdadero

Estado = dict[str, Any]
Contexto = dict[str, Any]


def id_numerico(b: object, que: str = "bloque") -> None:
    """Exige que un id de bloque sea un número (``int``; también ``float``).

    Decisión de traducción [PROP] (revisión de la Sesión 9, aviso 3): en JS un id ``"4"``
    no es ``===`` a ``4``, así que no encuentra el bloque de origen ni sus conflictos, y
    a la vez ``conteos["4"]`` sí lee el bloque 4. Esa mezcla no se reproduce: un texto,
    un bool o ``None`` lanzan ``TypeError``. La API convierte con ``int`` antes de llamar.
    """
    if isinstance(b, bool) or not isinstance(b, numbers.Real):
        raise TypeError(f"{que} debe ser un número (id 0-34), no {b!r}: conviértelo con int")


def sin_prototipo(d: Mapping[str, Any], k: str, que: str) -> None:
    """Lanza ``NotImplementedError`` si ``k`` solo existe en ``Object.prototype`` (inalcanzable)."""
    if k not in d and k in PROTOTIPO:
        raise NotImplementedError(f"{que} {k!r}: clave de Object.prototype")


def bloques_de(bloques_por_paralelo: Mapping[str, Any], paralelo: object) -> list[Any]:
    """``bloquesPorParalelo[paralelo] || []``."""
    k = clave_js(paralelo)
    sin_prototipo(bloques_por_paralelo, k, "bloques del paralelo")
    v = bloques_por_paralelo.get(k)
    return v if verdadero(v) else []


def indice_inverso(fotografia: Sequence[Sequence[object] | None]) -> dict[str, list[int]]:
    """Paralelo → índices de los alumnos que lo toman, en orden de la fotografía.

    Un alumno que repite un paralelo aparece dos veces, como en JS. Claves de texto en
    el orden de ``for…in`` de JS.

    Origen: PF_Todo.gs › pfIndiceInverso_
    """
    indice: dict[str, list[int]] = {}
    for i, paralelos in enumerate(fotografia):
        for p in paralelos or []:
            k = clave_js(p)
            sin_prototipo(indice, k, "paralelo")
            indice.setdefault(k, []).append(i)
    return ordenar_claves(indice)


def clonar_estado(estado: Mapping[str, Any]) -> Estado:
    """Copia de los totales y los histogramas (las otras claves no se copian).

    Origen: PF_Todo.gs › pfClonarEstado_
    """
    return {
        "totVentana": estado.get("totVentana"),
        "totVentanaCruda": estado.get("totVentanaCruda"),
        "totChoques": estado.get("totChoques"),
        "conCarga": estado.get("conCarga"),
        "histVentanaCruda": dict(ordenar_claves(estado["histVentanaCruda"])),
        "histChoques": dict(ordenar_claves(estado["histChoques"])),
    }


def mover_en_histograma(hist: MutableMapping[str, Any], desde: object, hacia: object) -> None:
    """Un alumno pasa de la casilla ``desde`` a ``hacia``, en el sitio.

    ``hist[desde] = (hist[desde] || 0) - 1``; si queda en 0 o menos, se borra (la clave
    se va; si vuelve, entra al final, como en JS); luego ``hist[hacia] += 1``. Las claves
    quedan en el orden de ``for…in`` de JS (números de menor a mayor primero).

    Origen: PF_Todo.gs › pfMoverEnHistograma_
    """
    kd, kh = clave_js(desde), clave_js(hacia)
    for k in (kd, kh):
        sin_prototipo(hist, k, "casilla del histograma")
    actual = hist.get(kd)
    hist[kd] = (actual if verdadero(actual) else 0) - 1
    if hist[kd] <= 0:
        del hist[kd]
    actual = hist.get(kh)
    hist[kh] = (actual if verdadero(actual) else 0) + 1
    ordenada = ordenar_claves(hist)
    hist.clear()
    hist.update(ordenada)


def mover_en_histograma_ordenado(hist: dict[str, Any], desde: object, hacia: object) -> None:
    """``mover_en_histograma`` para un histograma que ya está en el orden de JS (Sesión Rendimiento).

    Si ninguna clave se va ni llega, el orden no cambia y no hace falta reordenar; si alguna se va
    o llega, se reordena como ``mover_en_histograma``. Mismo resultado, para un ``hist`` ordenado
    (el de ``clonar_estado``, que ``aplicar_movimiento`` solo cambia con esta función).
    """
    kd, kh = clave_rapida(desde), clave_rapida(hacia)
    for k in (kd, kh):
        sin_prototipo(hist, k, "casilla del histograma")
    actual = hist.get(kd)
    n = (actual if verdadero(actual) else 0) - 1
    cambia = n <= 0
    if cambia:
        hist.pop(kd, None)
    else:
        hist[kd] = n
    actual = hist.get(kh)
    cambia = cambia or kh not in hist
    hist[kh] = (actual if verdadero(actual) else 0) + 1
    if cambia:
        ordenada = ordenar_claves(hist)
        hist.clear()
        hist.update(ordenada)


def bloques_con_movimiento(bloques_por_paralelo: Mapping[str, Any], paralelo: str,
                           bloque_desde: object, bloque_hasta: object) -> dict[str, Any]:
    """Copia superficial de los bloques por paralelo con el paralelo movido.

    Se quita el origen (``===``), se agrega el destino si no estaba y se ordena de menor
    a mayor. Las demás listas son las mismas (no se copian); las claves quedan en el orden
    de ``for…in`` de JS. Un destino fuera de 0…34 se agrega tal cual, como en JS; con
    ``NaN``, el orden de V8 14.6 (H8).

    Origen: PF_Todo.gs › pfBloquesConMovimiento_
    """
    nuevos = ordenar_claves(bloques_por_paralelo)  # for…in: las claves numéricas primero
    resultado: list[Any] = []
    ya_esta = False
    for b in bloques_de(bloques_por_paralelo, paralelo):
        if igual_estricto(b, bloque_desde):
            continue
        if igual_estricto(b, bloque_hasta):
            ya_esta = True
        resultado.append(b)
    if not ya_esta:
        resultado.append(bloque_hasta)
    if any(isinstance(b, bool) or not isinstance(b, numbers.Real) for b in resultado):
        raise TypeError("bloques que no son números: el sort (a - b) de JS los convertiría")
    nuevos[clave_js(paralelo)] = ordenar_numeros(resultado)  # con NaN, el orden de V8 14.6 (H8)
    return nuevos


def contexto(catalogo: Mapping[str, Any], fotografia: Sequence[Sequence[object] | None],
             config: Mapping[str, Any] | None = None, recursos: Mapping[str, Any] | None = None) -> Contexto:
    """Lo que usan los movimientos: catálogo, fotografía, índice, ocupación, bloques,
    recursos (o ``None``) y configuración (``config || pfConfigPorDefecto()``).

    ``bloquesPorParalelo`` es el mismo dict del catálogo (no una copia), como en JS.
    Quien llama puede reemplazarlo en el contexto (runTestsPF lo hace).

    Origen: PF_Todo.gs › pfContexto_
    """
    return {
        "catalogo": catalogo,
        "fotografia": fotografia,
        "indice": indice_inverso(fotografia),
        "ocupacion": ocupacion_desde_fotografia(fotografia),
        "bloquesPorParalelo": catalogo["bloquesPorParalelo"],
        "recursos": recursos if verdadero(recursos) else None,
        "config": config if verdadero(config) else config_por_defecto(),
    }


__all__ = ["Contexto", "Estado", "bloques_con_movimiento", "bloques_de", "clonar_estado", "contexto",
           "id_numerico", "indice_inverso", "mover_en_histograma", "sin_prototipo"]
