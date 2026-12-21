"""Estimación incremental de un movimiento (R-MOV-02, HANDOFF §5.4).

Mover un paralelo de bloque solo cambia las cifras de sus inscritos. Para cada uno se
guardan, una vez por (paralelo, bloque de origen), sus clases por bloque, sus ventanas
por día y sus cifras actuales; evaluar un destino es restar un bloque, sumar otro y
recalcular solo los días tocados.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, MutableSequence
from typing import Any

from motor.catalogo import ceros
from motor.constantes import BLOQUES_POR_DIA, TOTAL_BLOQUES, TOTAL_DIAS
from motor.fotografia import dia_enteros, traslape_de
from motor.metricas import VENTANAS_ANTIGUO, modo_ventanas_de_config, penalizar_ventana, umbral_ventana, ventana_dia
from motor.movimientos.estado import bloques_de, id_numerico, sin_prototipo
from motor.objeto_js import clave_js, igual_estricto, indice_js, verdadero

Preparacion = dict[str, Any]


def _casilla(b: Any) -> int | None:
    """Índice de ``conteos[b]`` si ``b >= 0 && b < 35``; ``None`` si no lo cumple.

    Un número no entero dentro del rango crearía en JS una propiedad que nunca se lee
    (``conteos[2.5]``): inalcanzable desde el catálogo, lanza ``NotImplementedError``.
    """
    if not (0 <= b < TOTAL_BLOQUES):  # NaN también sale
        return None
    if not float(b).is_integer():
        raise NotImplementedError(f"bloque no entero {b!r}")
    return int(b)


def preparar_movimiento(contexto: Mapping[str, Any], paralelo: str, bloque_desde: object) -> Preparacion:
    """Lo que no cambia entre destinos para mover ``paralelo`` desde ``bloque_desde``.

    ``{paralelo, desde, umbral, alumnos, quitar, bloquesActuales}``; ``alumnos[i]`` es
    ``{conteos, dias, antes: {choques, ventanaCruda, ventana}}`` del i-ésimo inscrito
    (orden del índice inverso). ``quitar``: el origen está entre los bloques del paralelo
    (``indexOf`` estricto). ``bloquesActuales`` es la misma lista del contexto.

    El original cuenta en ``fuera`` los bloques fuera de 0…34 y nunca usa la cifra [OBS]:
    no se porta. ``bloque_desde`` debe ser un número (``id_numerico``).

    Con ``config["modoVentanas"] == "v23"`` (RC3) las ventanas se cuentan en ese modo y
    ``prep`` lleva además ``modoVentanas``, que ``metricas_tras_mover`` respeta. En el modo
    antiguo esa clave no está, y ``prep`` es igual al del original.

    Origen: PF_Todo.gs › pfPrepararMovimiento_
    """
    id_numerico(bloque_desde, "bloque_desde")
    bpp = contexto["bloquesPorParalelo"]
    modo = modo_ventanas_de_config(contexto["config"])
    umbral = umbral_ventana(contexto["config"].get("ventanaIdeal"), modo_ventanas=modo)
    k = clave_js(paralelo)
    sin_prototipo(contexto["indice"], k, "paralelo")
    afectados = contexto["indice"].get(k) or []
    alumnos = []
    for a in afectados:
        conteos = ceros(TOTAL_BLOQUES)
        fila = indice_js(contexto["fotografia"], a)
        for p in fila if verdadero(fila) else []:
            kp = clave_js(p)
            sin_prototipo(bpp, kp, "bloques del paralelo")
            lista = bpp.get(kp)
            if not verdadero(lista):
                continue
            for b in lista:
                i = _casilla(b)
                if i is not None:
                    conteos[i] += 1
        choques = sum(n - 1 for n in conteos if n > 1)
        dias = [ventana_dia(conteos, d * BLOQUES_POR_DIA, modo_ventanas=modo) for d in range(TOTAL_DIAS)]
        cruda: float = 0
        for v in dias:
            cruda += v
        alumnos.append({
            "conteos": conteos, "dias": dias,
            "antes": {"choques": choques, "ventanaCruda": cruda, "ventana": penalizar_ventana(cruda, umbral)},
        })
    actuales = bloques_de(bpp, paralelo)
    prep: Preparacion = {
        "paralelo": paralelo, "desde": bloque_desde, "umbral": umbral, "alumnos": alumnos,
        "quitar": any(igual_estricto(b, bloque_desde) for b in actuales), "bloquesActuales": actuales,
    }
    if modo != VENTANAS_ANTIGUO:
        prep["modoVentanas"] = modo
    return prep


def metricas_tras_mover(al: Mapping[str, Any], prep: Mapping[str, Any], hasta: object) -> dict[str, float]:
    """``{choques, ventanaCruda, ventana}`` de un inscrito si su paralelo pasa a ``hasta``.

    Como ``bloques_con_movimiento``: se quita el origen (si está entre los bloques del
    paralelo y en 0…34) y se agrega el destino si no queda ya (``hasta === desde`` o no
    está entre los actuales) y está en 0…34; un destino fuera de rango no agrega nada.
    Choques: −1 si el origen tenía más de una clase, +1 si el destino ya tenía alguna.
    Ventanas: se recalculan solo los días tocados (una vez si es el mismo día).
    Con conteos ``int`` (los de ``preparar_movimiento``) los días van por ``dia_enteros``, que da
    lo mismo que ``ventana_dia`` (Sesión Rendimiento). Modifica ``al["conteos"]`` y lo deja como estaba. ``hasta`` debe ser un número: un texto,
    un bool o ``None`` lanzan ``TypeError`` (``id_numerico``).

    Origen: PF_Todo.gs › pfMetricasTrasMover_
    """
    id_numerico(hasta, "hasta")
    desde = prep["desde"]
    c: MutableSequence[int] = al["conteos"]
    agregar = (igual_estricto(hasta, desde) or not any(igual_estricto(b, hasta) for b in prep["bloquesActuales"])) \
        and 0 <= hasta < TOTAL_BLOQUES  # type: ignore[operator]
    quitar = verdadero(prep["quitar"]) and 0 <= desde < TOTAL_BLOQUES
    i_desde = _casilla(desde) if quitar else None
    i_hasta = _casilla(hasta) if agregar else None
    choques = al["antes"]["choques"]
    if i_desde is not None:
        if c[i_desde] > 1:
            choques -= 1
        c[i_desde] -= 1
    if i_hasta is not None:
        if c[i_hasta] >= 1:
            choques += 1
        c[i_hasta] += 1

    modo = prep.get("modoVentanas", VENTANAS_ANTIGUO)  # RC3
    cruda = al["antes"]["ventanaCruda"]
    d_desde = math.floor(i_desde / BLOQUES_POR_DIA) if i_desde is not None else -1
    d_hasta = math.floor(i_hasta / BLOQUES_POR_DIA) if i_hasta is not None else -1
    if d_desde >= 0:
        cruda += dia_enteros(c, d_desde * BLOQUES_POR_DIA, traslape_de(modo), modo) - al["dias"][d_desde]
    if d_hasta >= 0 and d_hasta != d_desde:
        cruda += dia_enteros(c, d_hasta * BLOQUES_POR_DIA, traslape_de(modo), modo) - al["dias"][d_hasta]

    if i_hasta is not None:
        c[i_hasta] -= 1
    if i_desde is not None:
        c[i_desde] += 1
    return {"choques": choques, "ventanaCruda": cruda, "ventana": penalizar_ventana(cruda, prep["umbral"])}
