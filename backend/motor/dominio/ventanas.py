"""Ventanas y choques de un alumno (R-MET-01 a R-MET-03).

Réplica exacta del código antiguo, con sus dos rarezas: un traslape (dos clases en el mismo bloque)
se cobra como 7 ventanas (B-06), y tener clases en la mañana y en la tarde suma una ventana de
almuerzo.
"""

import math
from collections.abc import Sequence

from motor.dominio.semana import BLOQUES_POR_DIA, TOTAL_BLOQUES, TOTAL_DIAS

UMBRAL_POR_DEFECTO = 4


def umbral_ventana(ventana_ideal: float | None) -> float:
    """V si es un número positivo; si no, 4.

    Origen: PF_Todo.gs › pfUmbralVentana_
    """
    if ventana_ideal is None or not math.isfinite(ventana_ideal) or ventana_ideal <= 0:
        return UMBRAL_POR_DEFECTO
    return ventana_ideal


def penalizar_ventana(total: float, umbral: float) -> float:
    """Sobre el umbral, el exceso se cobra al cuadrado (R-MET-02).

    Origen: PF_Todo.gs › pfPenalizarVentana_
    """
    return umbral + (total - umbral) ** 2 if total > umbral else total


def ventana_cruda(bloques_ocupados: Sequence[int]) -> int:
    """Ventanas sin penalizar de un alumno, a partir de sus bloques (con repeticiones si chocan).

    Origen: PF_Todo.gs › pfVentanaCruda_
    """
    if not bloques_ocupados:
        return 0
    por_dia: dict[int, list[int]] = {d: [] for d in range(TOTAL_DIAS)}
    for b in sorted(bloques_ocupados):
        dia = b // BLOQUES_POR_DIA
        if dia in por_dia:
            por_dia[dia].append(b % BLOQUES_POR_DIA)
    total = 0
    for d in range(TOTAL_DIAS):
        bd = por_dia[d]
        if len(bd) < 2:
            continue
        for k in range(len(bd) - 1):
            v = bd[k + 1] - bd[k] - 1
            total += BLOQUES_POR_DIA if v < 0 else v
        if bd[0] <= 3 and bd[-1] >= 4:
            total += 1
    return total


def ventana(bloques_ocupados: Sequence[int], ventana_ideal: float | None) -> float:
    """Ventana penalizada de un alumno (R-MET-02).

    Origen: PF_Todo.gs › pfVentana_
    """
    if not bloques_ocupados:
        return 0
    return penalizar_ventana(ventana_cruda(bloques_ocupados), umbral_ventana(ventana_ideal))


def ventana_dia(conteos: Sequence[int], desde: int) -> int:
    """``ventana_cruda`` de un solo día, a partir de cuántas clases hay en cada uno de sus 7 bloques.

    Origen: PF_Todo.gs › pfVentanaDia_
    """
    previo, total, primero, ultimo, n = -1, 0, -1, -1, 0
    for b in range(BLOQUES_POR_DIA):
        k = conteos[desde + b]
        if not k:
            continue
        if primero < 0:
            primero = b
        ultimo = b
        for _ in range(k):
            if previo >= 0:
                v = b - previo - 1
                total += BLOQUES_POR_DIA if v < 0 else v
            previo = b
            n += 1
    if n < 2:
        return 0
    if primero <= 3 and ultimo >= 4:
        total += 1
    return total


def ventana_de_conteos(conteos: Sequence[int], ventana_ideal: float | None) -> float:
    """``ventana`` a partir de los conteos por bloque, sin armar la lista de bloques.

    Origen: PF_Todo.gs › pfVentanaDeConteos_
    """
    total = sum(ventana_dia(conteos, d * BLOQUES_POR_DIA) for d in range(TOTAL_DIAS))
    return penalizar_ventana(total, umbral_ventana(ventana_ideal))


def ceros() -> list[int]:
    """Conteos vacíos, uno por bloque de la semana. Origen: PF_Todo.gs › pfCeros_"""
    return [0] * TOTAL_BLOQUES


def sumar_bloques(conteos: list[int], bloques: Sequence[int] | None, signo: int) -> None:
    """Suma ``signo`` a los conteos de cada bloque válido. Origen: PF_Todo.gs › pfSumarBloques_"""
    for b in bloques or ():
        if 0 <= b < TOTAL_BLOQUES:
            conteos[b] += signo


def bloques_desde_conteos(conteos: Sequence[int]) -> list[int]:
    """Origen: PF_Todo.gs › pfBloquesDesdeConteos_"""
    return [b for b, k in enumerate(conteos) for _ in range(k)]


def choques(bloques: Sequence[int]) -> int:
    """Cuántos bloques se repiten (R-MET-03). Origen: PF_Todo.gs › pfChoques_"""
    vistos: set[int] = set()
    repetidos = 0
    for b in bloques:
        if b in vistos:
            repetidos += 1
        else:
            vistos.add(b)
    return repetidos
