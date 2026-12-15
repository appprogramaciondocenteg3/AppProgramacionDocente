"""Parámetros de la predicción: valores por defecto y parámetros guardados.

Origen: Prediccion.gs › PRED_CONFIG (l. 44-98), PRED_EDITABLES y
cargarParametrosGuardados_ (l. 513-528). El original cambia el objeto global
``PRED_CONFIG``; aquí se devuelve un dict nuevo cada vez (specs/prediccion/SPEC.md).
"""

from __future__ import annotations

import copy
import math
import re
from collections.abc import Mapping
from typing import Any

from motor.formato import numero_js, redondear_js, texto_js
from motor.objeto_js import clave_js, ordenar_claves, pares_for_in, verdadero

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


_FALTA = object()  # la clave no está: undefined en JS


def _compuesto(v: object) -> bool:
    return isinstance(v, (list, tuple, Mapping))


def _entero(v: object, minimo: int, maximo: int, nombre: str) -> int:
    """``Math.round(Number(v))`` en [minimo, maximo]; si no, el error del original."""
    error = ValueError(f"{nombre}: debe ser un entero entre {minimo} y {maximo}.")
    if _compuesto(v):
        raise error  # [PROP] JS lo convertiría con Number (specs/prediccion-salida)
    n = math.nan if v is _FALTA else redondear_js(numero_js(v))
    if not math.isfinite(n) or n < minimo or n > maximo:
        raise error
    return int(n)  # -0 de JS se guarda como 0 (JSON.stringify(-0) es "0")


def _real(v: object, minimo: float, maximo: float, nombre: str) -> float:
    """``Number(String(v).replace(',', '.'))`` en [minimo, maximo]; si no, el error del original."""
    error = ValueError(f"{nombre}: debe estar entre {texto_js(minimo)} y {texto_js(maximo)}.")
    if _compuesto(v):
        raise error  # [PROP] como en _entero
    texto = "undefined" if v is _FALTA else texto_js(v)
    n = numero_js(texto.replace(",", ".", 1))
    if not math.isfinite(n) or n < minimo or n > maximo:
        raise error
    return 0.0 if n == 0 else n


def validar_parametros(p: Mapping[str, Any]) -> dict[str, Any]:
    """Valida los parámetros que llegan de la ventana; devuelve los valores limpios.

    Reproduce ``guardarParametrosPrediccion`` sin guardar (guardar es de la API, 13b):
    los mismos rangos y mensajes (``ValueError``), en el mismo orden (primero los
    ingresos de ICI, ICD e INF; los de otra carrera se descartan). Enteros con
    ``Math.round(Number(v))``; reales con ``Number(String(v).replace(',', '.'))``;
    ``PROB_DEL_CURSO_REAL`` y ``RESTRINGIR_HOM_ADELANTO`` con la veracidad de JS;
    ``PERIODO_IMPAR`` es verdadero solo con ``true`` o el texto ``"true"``.

    [PROP] Una lista u objeto en un campo numérico se rechaza con el mensaje del campo
    (JS lo convertiría con ``Number``); en ``PERIODO_IMPAR`` vale falso.

    Origen: ParametrosPrediccion.gs › guardarParametrosPrediccion
    """
    def campo(k: str) -> Any:
        return p[k] if k in p else _FALTA

    origen = campo("INGRESOS")
    origen = origen if origen is not _FALTA and verdadero(origen) else {}
    ingresos: dict[str, int] = {}
    for c in POR_DEFECTO["INGRESOS"]:
        v = origen.get(c) if isinstance(origen, Mapping) else None
        ingresos[c] = _entero(v if verdadero(v) else 0, 0, 1000, f"Ingresos {c}")
    periodo = campo("PERIODO_IMPAR")
    return {
        "N_SIMULACIONES": _entero(campo("N_SIMULACIONES"), 1, 200, "Réplicas"),
        "SEMILLA": _entero(campo("SEMILLA"), 0, 2147483647, "Semilla"),
        "MAX_CREDITOS": _real(campo("MAX_CREDITOS"), 1, 60, "Tope de créditos"),
        "RUIDO_PROB": _real(campo("RUIDO_PROB"), 0, 1, "Ruido de aprobación"),
        "RUIDO_PRIORIDAD": _real(campo("RUIDO_PRIORIDAD"), 0, 1, "Ruido de prioridad"),
        "PESO_PRERREQ": _real(campo("PESO_PRERREQ"), 0, 10, "Peso por dependientes"),
        "PROB_DEL_CURSO_REAL": campo("PROB_DEL_CURSO_REAL") is not _FALTA and verdadero(campo("PROB_DEL_CURSO_REAL")),
        "PERIODO_IMPAR": periodo is True or periodo == "true",
        "RESTRINGIR_HOM_ADELANTO": (campo("RESTRINGIR_HOM_ADELANTO") is not _FALTA
                                    and verdadero(campo("RESTRINGIR_HOM_ADELANTO"))),
        "N_OPTATIVOS": _entero(campo("N_OPTATIVOS"), 0, 10, "Optativos"),
        "INGRESOS": ingresos,
    }
