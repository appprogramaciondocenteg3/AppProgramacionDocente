"""Ventanas de un alumno (R-MET-01/02, HANDOFF §5.3), desde sus bloques o desde conteos.

Rarezas del original que se conservan: un traslape se cobra como 7 ventanas, y tener
clases en la mañana (bloque del día ≤ 3) y en la tarde (≥ 4) suma 1 (almuerzo).

Modo ``"v23"`` (Sesión RC3, ``motor.metricas.modo``): el traslape suma 0 (es choque, no
ventana) y la ventana ideal tiene que ser al menos 1. El almuerzo no cambia. Todas las
funciones reciben ``modo_ventanas=`` por palabra clave; por defecto, el modo antiguo.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from motor.constantes import BLOQUES_POR_DIA, TOTAL_DIAS
from motor.formato import numero_js
from motor.metricas.modo import VENTANAS_ANTIGUO, VENTANAS_V23, comprobar_modo, validar_ventana_ideal
from motor.metricas.numeros import _cuadrado, _numero
from motor.objeto_js import ordenar_numeros, verdadero

def umbral_ventana(ventana_ideal: object, *, modo_ventanas: str = VENTANAS_ANTIGUO) -> float:
    """``ventanaIdeal`` si es un número finito y positivo (tras ``Number()``); si no, 4.

    ``""``, ``None``, 0, -1, ∞ y ``"abc"`` → 4; ``"4"`` → 4; ``True`` → 1.
    En ``"v23"``: la ventana ideal tal cual si es un número de al menos 1; si no,
    ``VentanaIdealInvalida`` (no se reemplaza por 4).

    Origen: PF_Todo.gs › pfUmbralVentana_
    """
    if comprobar_modo(modo_ventanas) == VENTANAS_V23:
        return validar_ventana_ideal(ventana_ideal)
    v = numero_js(ventana_ideal)
    return v if math.isfinite(v) and v > 0 else 4


def penalizar_ventana(total: float, umbral: float) -> float:
    """``total`` si no pasa el umbral; si no, ``umbral + (total − umbral)²`` (R-MET-02).

    Origen: PF_Todo.gs › pfPenalizarVentana_
    """
    return umbral + _cuadrado(total - umbral) if total > umbral else total


def _traslape(modo_ventanas: str) -> int:
    """Lo que suma un traslape (dos clases en el mismo bloque): 7 en el modo antiguo, 0 en ``"v23"``."""
    return 0 if comprobar_modo(modo_ventanas) == VENTANAS_V23 else BLOQUES_POR_DIA


def _cruda(bloques: Sequence[object], modo_ventanas: str) -> float:
    """Cuerpo común de pfVentana_ y pfVentanaCruda_ (el original lo repite)."""
    traslape = _traslape(modo_ventanas)
    orden = ordenar_numeros([_numero(b) for b in bloques])
    por_dia: list[list[float]] = [[] for _ in range(TOTAL_DIAS)]
    for x in orden:
        # Math.floor(x / 7) fuera de 0…4 (negativo, ≥ 35, NaN, ±∞): porDia[dia] es
        # undefined y el bloque se ignora. Dentro, x ≥ 0 y el % de JS y Python coinciden.
        cociente = x / BLOQUES_POR_DIA
        if not math.isfinite(cociente):
            continue
        dia = math.floor(cociente)
        if 0 <= dia < TOTAL_DIAS:
            resto = x % BLOQUES_POR_DIA if isinstance(x, int) else math.fmod(x, BLOQUES_POR_DIA)
            por_dia[dia].append(resto)
    total: float = 0
    for bd in por_dia:
        if len(bd) < 2:
            continue
        for k in range(len(bd) - 1):
            v = bd[k + 1] - bd[k] - 1
            if v < 0:
                v = traslape  # antiguo: se cobra como un día de ventanas; v23: es choque
            total += v
        if bd[0] <= 3 and bd[-1] >= 4:
            total += 1  # almuerzo
    return total


def ventana_cruda(bloques: Sequence[object] | None, *, modo_ventanas: str = VENTANAS_ANTIGUO) -> float:
    """Ventanas de un alumno sin penalizar (R-MET-01), sumando los 5 días.

    ``bloques``: ids 0–34 con repeticiones (un traslape aparece dos veces). Lo que no
    cae en un día (negativos, ≥ 35, ``NaN``, ±∞) se ignora, como en JS. En ``"v23"``,
    ``[0, 0]`` → 0 y ``[0, 0, 2]`` → 1.

    Origen: PF_Todo.gs › pfVentanaCruda_
    """
    comprobar_modo(modo_ventanas)
    if not bloques:
        return 0
    return _cruda(bloques, modo_ventanas)


def ventana(bloques: Sequence[object] | None, ventana_ideal: object, *,
            modo_ventanas: str = VENTANAS_ANTIGUO) -> float:
    """Ventanas penalizadas de un alumno (R-MET-02): ``penalizar(cruda, umbral)``.

    Ejemplo (G-02, V = 4): ``[0, 6]`` → cruda 6, penalizada 4 + 2² = 8; ``[0, 0]`` →
    cruda 7 (traslape), penalizada 4 + 3² = 13. En ``"v23"``, ``[0, 0]`` → 0, y la ventana
    ideal se valida aunque el alumno no tenga clases.

    Origen: PF_Todo.gs › pfVentana_
    """
    if comprobar_modo(modo_ventanas) == VENTANAS_V23:
        validar_ventana_ideal(ventana_ideal)
    if not bloques:
        return 0
    umbral = umbral_ventana(ventana_ideal, modo_ventanas=modo_ventanas)
    return penalizar_ventana(_cruda(bloques, modo_ventanas), umbral)


def _conteo(conteos: Sequence[Any], i: int) -> Any:
    """``conteos[i]`` de JS: fuera de la lista es undefined (Python no envuelve negativos)."""
    return conteos[i] if 0 <= i < len(conteos) else None


def _veces(k: Any) -> int:
    """Vueltas de ``for (j = 0; j < k; j++)``: ``None``, ``NaN`` o ≤ 0 → 0; 1.5 → 2.

    Con ∞ el bucle de JS no termina: lanza ``NotImplementedError``.
    """
    k = math.nan if k is None else _numero(k)
    if math.isnan(k) or k <= 0:
        return 0
    if math.isinf(k):
        raise NotImplementedError("conteo infinito: en JS el bucle no termina")
    return math.ceil(k)


def ventana_dia(conteos: Sequence[Any], desde: int, *, modo_ventanas: str = VENTANAS_ANTIGUO) -> float:
    """Ventana cruda de un día a partir de las clases por bloque (más de una = traslape).

    ``conteos[desde + b]`` para ``b`` de 0 a 6. Igual que ``ventana_cruda`` para ese día,
    en el mismo modo.

    Origen: PF_Todo.gs › pfVentanaDia_
    """
    traslape = _traslape(modo_ventanas)
    previo, total, primero, ultimo, n = -1, 0, -1, -1, 0
    for b in range(BLOQUES_POR_DIA):
        i = desde + b  # conteos[2.5] es undefined; conteos[7.0] es conteos[7]
        entero = isinstance(i, int) or (isinstance(i, float) and i.is_integer())
        k = _conteo(conteos, int(i)) if entero else None
        if not verdadero(k):
            continue
        if primero < 0:
            primero = b
        ultimo = b
        for _ in range(_veces(k)):
            if previo >= 0:
                v = b - previo - 1
                total += traslape if v < 0 else v
            previo = b
            n += 1
    if n < 2:
        return 0
    if primero <= 3 and ultimo >= 4:
        total += 1
    return total


def ventana_de_conteos(conteos: Sequence[Any], ventana_ideal: object, *,
                       modo_ventanas: str = VENTANAS_ANTIGUO) -> float:
    """``ventana`` sobre los conteos por bloque (35), sin armar la lista de bloques.

    Origen: PF_Todo.gs › pfVentanaDeConteos_
    """
    umbral = umbral_ventana(ventana_ideal, modo_ventanas=modo_ventanas)
    total = 0
    for d in range(TOTAL_DIAS):
        total += ventana_dia(conteos, d * BLOQUES_POR_DIA, modo_ventanas=modo_ventanas)
    return penalizar_ventana(total, umbral)


def bloques_desde_conteos(conteos: Sequence[Any]) -> list[int]:
    """Lista de bloques con repeticiones: ``[0, 2, 0, 1]`` → ``[1, 1, 3]``.

    Origen: PF_Todo.gs › pfBloquesDesdeConteos_
    """
    res: list[int] = []
    for b, k in enumerate(conteos):
        res.extend([b] * _veces(k))
    return res
