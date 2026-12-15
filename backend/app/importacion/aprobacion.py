"""Componente G: aprobación por sigla y paralelos del semestre anterior (antes en ``test.gs``).

Las dos funciones puras se portan tal cual, con las matrices como las da ``getValues()``
(``None`` y celdas que faltan valen ``""``). Los datos ya no son constantes del código: llegan
en la hoja ``AprobacionAnterior`` del XLSX importado [PROP] y se aplican sobre la copia
importada de MALLAS y de la hoja de asignaturas. specs/importacion/SPEC.md, «Componente G».
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

from motor.formato import ESPACIO_JS, recortar_js, redondear_js, texto_js
from motor.prediccion.lectura import parse_float_js

_ESPACIOS = re.compile(ESPACIO_JS + "+")


def _valor(fila: Sequence[Any], i: int) -> Any:
    """``f[i]`` de una fila de ``getValues()``: nunca ``undefined`` ni ``null``, sino ``""``."""
    v = fila[i] if 0 <= i < len(fila) else None
    return "" if v is None else v


def _cadena(v: Any) -> str:
    """``String(v)`` de JS."""
    return texto_js("" if v is None else v)


def calcular_prob_aprobacion(datos: Sequence[Sequence[Any]], aprob: Mapping[str, Sequence[float]]) -> dict[str, Any]:
    """Nueva columna ``prob_aprob`` de MALLAS: por fila, el promedio de la aprobación de la
    clave y sus equivalentes (``Homologaciones`` y ``Se Dicta Homologable?``) con dato,
    redondeado a 2 decimales con ``Math.round``. Sin dato, la fila queda como estaba.

    Devuelve ``{col, columna, cambios, sinDato}``; un cambio es una fila sin valor previo o
    que difiere en más de 0,005. Lanza ``ValueError`` si falta una columna.

    Origen: test.gs › calcularProbAprobacion_
    """
    e = [recortar_js(_cadena(x)) for x in datos[0]]

    def indice(n: str) -> int:
        return e.index(n) if n in e else -1

    i_c, i_p, i_h, i_a, i_k = (indice(n) for n in ("Clave", "prob_aprob", "Homologaciones",
                                                    "Se Dicta Homologable?", "Carrera"))
    if -1 in (i_c, i_p, i_h, i_a):
        raise ValueError('MALLAS necesita "Clave", "prob_aprob", "Homologaciones" y "Se Dicta Homologable?".')

    def lista(v: Any) -> list[str]:
        return [s for s in (recortar_js(x) for x in _cadena(v).split(",")) if s]

    columna: list[list[Any]] = []
    cambios: list[dict[str, Any]] = []
    sin_dato: list[str] = []
    for f in datos[1:]:
        clave = recortar_js(_cadena(_valor(f, i_c)))
        if not clave:
            columna.append([_valor(f, i_p)])
            continue
        grupo = [k for k in dict.fromkeys([clave, *lista(_valor(f, i_h)), *lista(_valor(f, i_a))]) if k in aprob]
        if not grupo:
            columna.append([_valor(f, i_p)])
            sin_dato.append(clave)
            continue
        suma: float = 0
        for k in grupo:
            suma = suma + aprob[k][0]
        nuevo = redondear_js(suma / len(grupo) * 100) / 100
        previo = _valor(f, i_p)
        if isinstance(previo, (int, float)) and not isinstance(previo, bool):
            antes = float(previo)
        else:
            antes = parse_float_js(_cadena(previo).replace(",", ".", 1))
        columna.append([nuevo])
        if math.isnan(antes) or abs(antes - nuevo) > 0.005:
            cambios.append({"clave": clave, "carrera": "" if i_k == -1 else recortar_js(_cadena(_valor(f, i_k))),
                            "antes": "" if math.isnan(antes) else previo if isinstance(previo, (int, float)) else antes,
                            "nuevo": nuevo, "cursos": grupo})
    return {"col": i_p, "columna": columna, "cambios": cambios, "sinDato": list(dict.fromkeys(sin_dato))}


def calcular_paralelos(datos: Sequence[Sequence[Any]], paralelos: Mapping[str, int],
                       titulo: str = r"^paralelos 2026$") -> dict[str, Any]:
    """Nueva columna de paralelos del semestre anterior en la hoja de asignaturas: el número de
    paralelos de cada sigla con dato; las demás quedan como estaban.

    ``titulo`` es la expresión del encabezado (sin distinguir mayúsculas); el código antiguo la
    tenía fija en «Paralelos 2026». Devuelve ``{col, titulo, columna, conDato, cambios, sinDato}``;
    lanza ``ValueError`` si falta «Clave» o esa columna.

    Origen: test.gs › calcularParalelos_
    """
    def norm(x: Any) -> str:
        return recortar_js(_ESPACIOS.sub(" ", _cadena(x)))

    e = [norm(x) for x in datos[0]]
    i_c = e.index("Clave") if "Clave" in e else -1
    patron = re.compile(titulo, re.IGNORECASE)
    i_p = next((k for k, h in enumerate(e) if patron.search(h)), -1)
    if i_c == -1 or i_p == -1:
        raise ValueError('La hoja necesita las columnas "Clave" y "Paralelos 2026" en la fila 1.')
    columna: list[list[Any]] = []
    sin_dato: list[str] = []
    con_dato = cambios = 0
    for f in datos[1:]:
        clave = recortar_js(_cadena(_valor(f, i_c)))
        actual = _valor(f, i_p)
        if clave and clave in paralelos:
            columna.append([paralelos[clave]])
            con_dato += 1
            if not (isinstance(actual, (int, float)) and not isinstance(actual, bool) and actual == paralelos[clave]):
                cambios += 1
        else:
            columna.append([actual])
            if clave and clave != "OII":
                sin_dato.append(clave)
    return {"col": i_p, "titulo": e[i_p], "columna": columna, "conDato": con_dato, "cambios": cambios,
            "sinDato": sin_dato}


def aplicar_columna(datos: list[list[Any]], col: int, columna: Sequence[Sequence[Any]]) -> None:
    """Escribe ``columna`` (una celda por fila, desde la 2) en la columna ``col`` de ``datos``."""
    for fila, (valor,) in zip(datos[1:], columna):
        while len(fila) <= col:
            fila.append(None)
        fila[col] = valor
