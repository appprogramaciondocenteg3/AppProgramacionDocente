"""Choques, métricas por alumno, estado de la fotografía y distribución (R-MET-03).

Los histogramas y ``vistos`` son objetos de JS: claves siempre texto (``clave_js``).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from motor.formato import numero_js, redondear_js
from motor.metricas.modo import VENTANAS_ANTIGUO, VENTANAS_V23, comprobar_modo, validar_ventana_ideal
from motor.metricas.numeros import _dividir
from motor.metricas.ventanas import ventana, ventana_cruda
from motor.objeto_js import PROTOTIPO, clave_js, en_objeto, leer, ordenar_claves, ordenar_numeros, verdadero

# Claves de Object.prototype cuyo valor no tiene largo (``__proto__``) o tiene largo 0:
# en ``pfBloquesDeAlumno_`` no agregan nada. Las demás funciones tienen largo ≥ 1 y
# agregarían ``undefined`` a los bloques (no se reproduce; ver bloques_de_alumno).
_PROTOTIPO_SIN_BLOQUES = frozenset({"__proto__", "toString", "valueOf", "toLocaleString"})

Estado = dict[str, Any]


def bloques_de_alumno(paralelos: Sequence[object], bloques_por_paralelo: Mapping[str, Any]) -> list[Any]:
    """Bloques de todos los paralelos del alumno, en orden y con repeticiones.

    Un paralelo que no está en ``bloques_por_paralelo`` no aporta nada. Uno que es clave
    de ``Object.prototype`` (inalcanzable desde el catálogo): ``toString``, ``valueOf``,
    ``toLocaleString`` y ``__proto__`` no aportan nada, como en JS; los demás lanzan
    ``NotImplementedError`` (en JS agregarían ``undefined``).

    Origen: PF_Todo.gs › pfBloquesDeAlumno_
    """
    bloques: list[Any] = []
    for p in paralelos:
        k = clave_js(p)
        if k not in bloques_por_paralelo and k in PROTOTIPO:
            if k in _PROTOTIPO_SIN_BLOQUES:
                continue
            raise NotImplementedError(f"paralelo {k!r}: clave de Object.prototype")
        lista = leer(bloques_por_paralelo, k)
        if not verdadero(lista):
            continue
        bloques.extend(lista)
    return bloques


def choques(bloques: Sequence[object]) -> int:
    """Choques de un alumno (R-MET-03): Σ por bloque de (clases en el bloque − 1).

    El bloque se compara como clave de JS: ``5``, ``5.0`` y ``"5"`` son el mismo, y
    dos ``NaN`` también (clave ``"NaN"``). Una clave de ``Object.prototype``
    (``"constructor"``, ``"toString"``…) ya «está» en ``vistos``: cada aparición cuenta
    como choque, también la primera (inalcanzable desde el catálogo, cuyos bloques son
    números; revisión de la Sesión 6, H1).

    Origen: PF_Todo.gs › pfChoques_
    """
    vistos: set[str] = set()
    repetidos = 0
    for b in bloques:
        k = clave_js(b)
        if en_objeto(k, vistos):
            repetidos += 1
        else:
            vistos.add(k)
    return repetidos


def metricas_alumno(paralelos: Sequence[object], bloques_por_paralelo: Mapping[str, Any],
                    ventana_ideal: object, *, modo_ventanas: str = VENTANAS_ANTIGUO) -> dict[str, float]:
    """``{ventana, ventanaCruda, choques}`` de un alumno en un horario dado.

    En ``"v23"`` (RC3) las ventanas no cobran los traslapes; los choques no cambian.

    Origen: PF_Todo.gs › pfMetricasAlumno_
    """
    bloques = bloques_de_alumno(paralelos, bloques_por_paralelo)
    return {
        "ventana": ventana(bloques, ventana_ideal, modo_ventanas=modo_ventanas),
        "ventanaCruda": ventana_cruda(bloques, modo_ventanas=modo_ventanas),
        "choques": choques(bloques),
    }


def estado_desde_fotografia(fotografia: Sequence[Sequence[object] | None],
                            bloques_por_paralelo: Mapping[str, Any], ventana_ideal: object, *,
                            modo_ventanas: str = VENTANAS_ANTIGUO) -> Estado:
    """Totales e histogramas de la fotografía (una lista de paralelos por alumno).

    Los alumnos con ``None`` o sin paralelos no cuentan (``conCarga``). Histogramas:
    ``{cifra (texto): alumnos}`` en el orden de JS (claves numéricas de menor a mayor).

    En ``"v23"`` (RC3) la ventana ideal se valida al empezar, aunque nadie tenga carga.

    Origen: PF_Todo.gs › pfEstadoDesdeFotografia_
    """
    if comprobar_modo(modo_ventanas) == VENTANAS_V23:
        validar_ventana_ideal(ventana_ideal)
    estado: Estado = {
        "totVentana": 0, "totVentanaCruda": 0, "totChoques": 0, "conCarga": 0,
        "histVentanaCruda": {}, "histChoques": {},
    }
    for paralelos in fotografia:
        if paralelos is None or len(paralelos) == 0:
            continue
        estado["conCarga"] += 1
        m = metricas_alumno(paralelos, bloques_por_paralelo, ventana_ideal, modo_ventanas=modo_ventanas)
        estado["totVentana"] += m["ventana"]
        estado["totVentanaCruda"] += m["ventanaCruda"]
        estado["totChoques"] += m["choques"]
        for hist, cifra in (("histVentanaCruda", m["ventanaCruda"]), ("histChoques", m["choques"])):
            k = clave_js(cifra)
            estado[hist][k] = (estado[hist].get(k) or 0) + 1
    estado["histVentanaCruda"] = ordenar_claves(estado["histVentanaCruda"])
    estado["histChoques"] = ordenar_claves(estado["histChoques"])
    return estado


def distribucion(histograma: Mapping[Any, Any], total: float) -> list[dict[str, Any]]:
    """Distribución acumulada de un histograma: «cuántos alumnos con 5 ventanas o menos».

    Filas ``{valor, alumnos, acumulado, porcentaje}`` ordenadas por ``Number(clave)``;
    porcentaje con un decimal (``Math.round(acum / total · 1000) / 10``).
    Como en JS, la fila se lee con ``String(Number(clave))``: ``"05"`` lee la casilla
    ``"5"``, y una clave sin número (``"x"`` → ``NaN``) o que no vuelve a sí misma
    (``"1e3"`` → ``"1000"``) da ``alumnos`` ``None`` (undefined; JSON lo omite) y
    ``acumulado`` ``NaN`` desde ahí (una casilla ``None``, null, suma 0). Con ``NaN`` el orden es el de V8 14.6 (H8).

    Origen: PF_Todo.gs › pfDistribucion_
    """
    textos: dict[str, Any] = {}
    for k, v in histograma.items():
        clave = clave_js(k)
        if clave in textos:
            raise ValueError(f"{k!r} y otra clave son la misma clave en JS: {clave!r}")
        textos[clave] = v
    claves = ordenar_numeros([numero_js(k) for k in ordenar_claves(textos)])
    acumulado: float = 0
    filas = []
    for c in claves:
        clave = clave_js(c)
        alumnos = textos.get(clave)  # ausente: undefined (suma NaN); None: null (suma 0)
        if isinstance(alumnos, str):
            raise TypeError(f"casilla {c!r} no es un número: {alumnos!r}")
        if clave not in textos:
            acumulado = math.nan
        else:
            acumulado = acumulado + (0 if alumnos is None else alumnos)
        filas.append({
            "valor": c,
            "alumnos": alumnos,
            "acumulado": acumulado,
            "porcentaje": redondear_js(_dividir(acumulado, total) * 1000) / 10 if total > 0 else 0,
        })
    return filas
