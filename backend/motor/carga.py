"""Carga del profesor (V-19, Sesión RC6; specs/carga-profesor/SPEC.md).

Regla confirmada por Ignacio (R-PRO-07) [CONF Ignacio 2026-12-10 y 2026-12-14]: la carga se
mide en **horas**, los bloques de las actividades del profesor por las horas que vale un bloque
(parámetro configurable); una actividad compartida suma completa a cada profesor que participa
(no se divide); jerarquizados y asociados se calculan igual; no entran actividades fuera de la
grilla. El código antiguo no la calcula (en la planilla es una fórmula): no hay referencia de
paridad, y este módulo no cambia nada de lo portado (ARQUITECTURA A10).

Detalles del equipo [PROP] (R-PRO-07 y specs/carga-profesor):

- Solo cuentan cátedra, taller y laboratorio: las ayudantías y las réplicas no atan al profesor
  (R-PRO-01, R-CAT-04), y por eso no suman.
- Un laboratorio dividido (el mismo paralelo y actividad en dos salas del mismo bloque) cuenta
  una vez (B-07): se cuenta cada ``(paralelo, bloque, actividad)`` distinto.
- El profesor de cada clase es el mismo que ven los recursos (``construir_recursos``): el de la
  tabla de la RC5 si nombra esa actividad del paralelo, y si no el de «A, B» (R-PRO-02). Así la
  carga cuenta las correcciones (``trabajo["profesoresPorActividad"]``).
- Un profesor es su nombre sin distinguir mayúsculas, como las claves de ``profesorEnBloque``;
  se muestra con la primera escritura que aparece.

Lógica pura: recibe el catálogo (con la grilla de ahora) y devuelve una lista.
"""

from __future__ import annotations

from collections.abc import Mapping
from numbers import Real
from typing import Any

from motor.catalogo.modo import normalizacion_de
from motor.catalogo.normalizacion import texto
from motor.formato import orden_utf16_js
from motor.objeto_js import clave_js, leer, verdadero
from motor.profesor_actividad import profesores_con_tabla
from motor.recursos import ACTIVIDADES_CON_PROFESOR, paralelos_con_taller, profesores_de_clase

Tabla = Mapping[str, Mapping[str, Mapping[str, Any]]]

# Columna de la salida para cada actividad que suma (en el orden de PF_ACTIVIDADES_CON_PROFESOR).
COLUMNAS: Mapping[str, str] = {"CATEDRA": "catedra", "TALLER": "taller", "LABORATORIO": "laboratorio"}


def _validar_horas(horas_por_bloque: object) -> None:
    """Un número real, mayor que cero y finito (``json.loads`` acepta ``Infinity``, y la carga
    en horas infinitas no se podría escribir en JSON; revisión de la RC6)."""
    if (isinstance(horas_por_bloque, bool) or not isinstance(horas_por_bloque, Real)
            or not horas_por_bloque > 0 or horas_por_bloque == float("inf")):
        raise ValueError(f"horas_por_bloque debe ser un número mayor que cero (llegó {horas_por_bloque!r}).")


def profesores_de_entrada(entrada: Mapping[str, Any], con_taller: Mapping[str, Any],
                          tabla: Tabla | None = None) -> list[str]:
    """Los profesores de una clase del catálogo, como los pone ``construir_recursos``: ``[]``
    si es réplica o no ata al profesor; los de la tabla si la nombra; si no, R-PRO-02."""
    if verdadero(entrada.get("replica")) or entrada.get("actividad") not in ACTIVIDADES_CON_PROFESOR:
        return []
    de_tabla = profesores_con_tabla(entrada, tabla)
    if de_tabla is not None:
        return de_tabla
    paralelo = clave_js(entrada["paralelo"])
    return profesores_de_clase(entrada.get("profesor"), entrada.get("actividad"), leer(con_taller, paralelo))


def carga_profesores(catalogo: Mapping[str, Any], horas_mallas: Mapping[str, Any] | None = None,
                     tabla: Tabla | None = None, *, horas_por_bloque: float) -> list[dict[str, Any]]:
    """La carga de cada profesor con clases en la grilla (V-19, R-PRO-07).

    ``[{profesor, catedra, taller, laboratorio, bloques, horas, paralelos}]``:

    - ``catedra``, ``taller``, ``laboratorio``: bloques semanales de cada actividad, contando
      cada ``(paralelo, bloque, actividad)`` una vez (laboratorio dividido, B-07);
    - ``bloques``: su suma; ``horas``: ``bloques * horas_por_bloque``, sin redondear (la
      interfaz decide cómo mostrarlas);
    - ``paralelos``: los paralelos que suman, en el orden de sus clases.

    ``horas_mallas``: ``config["horasMallas"]``, para saber qué paralelos tienen taller
    (R-PRO-02). ``tabla``: la de ``profesor_actividad`` (``trabajo["profesoresPorActividad"]``),
    que manda sobre «A, B» en las actividades que nombra. ``horas_por_bloque``: obligatorio,
    número mayor que cero (``ValueError`` si no); su valor lo decide quien llama.

    Orden: por nombre en mayúsculas (unidades UTF-16, como ``lista_profesores``); quien lo
    muestra puede reordenar. Un profesor sin clases que sumen no sale.
    """
    _validar_horas(horas_por_bloque)
    entradas = catalogo.get("entradas") or []
    con_taller = paralelos_con_taller(entradas, horas_mallas, normalizacion=normalizacion_de(catalogo))
    filas: dict[str, dict[str, Any]] = {}
    vistos: set[tuple[str, str, str, str]] = set()
    for e in entradas:
        profesores = profesores_de_entrada(e, con_taller, tabla)
        paralelo, actividad = clave_js(e["paralelo"]), e["actividad"]
        bloque = clave_js(e["bloque"])
        for nombre in profesores:
            clave = texto(nombre).upper()
            if not clave or (clave, paralelo, bloque, actividad) in vistos:
                continue
            vistos.add((clave, paralelo, bloque, actividad))
            fila = filas.get(clave)
            if fila is None:
                fila = filas[clave] = {"profesor": texto(nombre), **{c: 0 for c in COLUMNAS.values()},
                                       "bloques": 0, "horas": 0, "paralelos": []}
            fila[COLUMNAS[actividad]] += 1
            fila["bloques"] += 1
            if paralelo not in fila["paralelos"]:
                fila["paralelos"].append(paralelo)
    for fila in filas.values():
        fila["horas"] = fila["bloques"] * horas_por_bloque
    return [filas[k] for k in sorted(filas, key=orden_utf16_js)]


__all__ = ["COLUMNAS", "carga_profesores", "profesores_de_entrada"]
