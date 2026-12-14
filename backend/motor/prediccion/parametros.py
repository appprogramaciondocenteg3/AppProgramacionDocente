"""Parámetros de la predicción: valores por defecto y parámetros guardados.

Origen: Prediccion.gs › PRED_CONFIG (l. 44-98), PRED_EDITABLES y
cargarParametrosGuardados_ (l. 513-528). El original cambia el objeto global
``PRED_CONFIG``; aquí se devuelve un dict nuevo cada vez (specs/prediccion/SPEC.md).
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from typing import Any

from motor.objeto_js import clave_js, ordenar_claves, pares_for_in

# Valores por defecto de PRED_CONFIG que usa el motor. Las claves de la forma de la
# hoja PREDICCION (FILA_*, COL_*) y los nombres de hojas son de la escritura (14b) y
# de la importación (13a); no entran aquí.
POR_DEFECTO: dict[str, Any] = {
    "N_SIMULACIONES": 20,
    "SEMILLA": 12345,
    "MAX_CREDITOS": 23,
    "RUIDO_PROB": 0.1,
    "RUIDO_PRIORIDAD": 0.1,
    "PESO_PRERREQ": 0.1,
    "SEMESTRE_TOPE": 13,
    "N_OPTATIVOS": 4,
    "CREDITOS_OPTATIVO": 4,
    "PREFIJO_OPTATIVO_EN_CURSO": "OII",
    "PROB_DEL_CURSO_REAL": True,
    "PERIODO_IMPAR": True,
    "RESTRINGIR_HOM_ADELANTO": True,
    "INGRESOS": {"ICI": 0, "ICD": 0, "INF": 0},
}

# Lo que la ventana de parámetros puede cambiar (PRED_EDITABLES), en su orden.
EDITABLES: tuple[str, ...] = (
    "N_SIMULACIONES", "SEMILLA", "MAX_CREDITOS", "RUIDO_PROB", "RUIDO_PRIORIDAD",
    "PESO_PRERREQ", "PROB_DEL_CURSO_REAL", "N_OPTATIVOS", "INGRESOS", "PERIODO_IMPAR",
    "RESTRINGIR_HOM_ADELANTO",
)

# Prerrequisito del optativo por malla (no editable). ICI_ e INF_ no tienen.
PRERREQ_OPTATIVO: Mapping[str, tuple[str, ...]] = {
    "ICD": ("ICD3153",), "ICI": ("ICI3170",), "INF": ("INF2223",),
}

# El «.» de una expresión de JS no calza estos fines de línea; el de Python solo excluye \n.
_PUNTO_JS = "[^\n\r  ]"

# Carrera y plan de ALUMNOS → código de malla (PRED_CONFIG.CARRERAS, no editable).
# Gana la primera regla que calza; ``plan`` es opcional.
CARRERAS: tuple[tuple[str, re.Pattern[str], str | None], ...] = (
    ("ICI_", re.compile(f"CIVIL{_PUNTO_JS}*INFORMATICA"), "101-1"),
    ("INF_", re.compile(f"EJECUCION{_PUNTO_JS}*INFORMATICA"), None),
    ("ICD", re.compile("CIENCIA DE DATOS"), None),
    ("ICI", re.compile(f"CIVIL{_PUNTO_JS}*INFORMATICA"), None),
    ("INF", re.compile("INFORMATICA"), None),
)


def _asignar_ingresos(base: Mapping[str, Any], guardado: object) -> dict[str, Any]:
    """``Object.assign({}, base, guardado)``: copia las propiedades propias enumerables.

    Un número, bool o ``None`` no aporta nada; un texto aporta sus caracteres por índice
    y una lista sus elementos, como en JS. ``__proto__`` cambiaría el prototipo y no
    queda como clave propia.
    """
    resultado = {clave_js(k): v for k, v in base.items()}
    for k, v in pares_for_in(guardado):
        if k != "__proto__":
            resultado[k] = v
    return ordenar_claves(resultado)


def cargar_parametros(guardados: object) -> dict[str, Any]:
    """Valores por defecto con los parámetros guardados encima; dict nuevo.

    ``guardados`` es lo que da ``JSON.parse`` del texto guardado (la API pasa ``{}``
    si no hay nada guardado o el texto no es JSON, como el ``try`` del original). Se
    copia toda clave de ``EDITABLES`` presente, también un ``None`` (el ``null`` de
    JS no es ``undefined``) y sin validar: la validación es de la ventana
    (``guardarParametrosPrediccion``). Con ``guardados`` en ``None`` lanza
    ``TypeError``, como ``null[k]`` en JS.

    Origen: Prediccion.gs › cargarParametrosGuardados_
    """
    if guardados is None:
        raise TypeError("Cannot read properties of null")
    parametros = copy.deepcopy(POR_DEFECTO)
    if not isinstance(guardados, Mapping):
        return parametros
    for k in EDITABLES:
        if k not in guardados:
            continue
        valor = guardados[k]
        parametros[k] = _asignar_ingresos(parametros["INGRESOS"], valor) if k == "INGRESOS" else valor
    return parametros


def editables(parametros: Mapping[str, Any]) -> dict[str, Any]:
    """Los valores de ``EDITABLES``, en su orden (``obtenerParametrosPrediccion``)."""
    return {k: parametros[k] for k in EDITABLES}
