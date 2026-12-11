"""Fotografía comprimida en texto: formato PF1 (HANDOFF §4.2; specs/fotografia/SPEC.md).

``PF1;<ancho>;<n>;<paralelos separados por coma>\\n<fila>,<fila>,…``: cada fila junta los
índices de sus paralelos en base 36, rellenados a ``ancho`` caracteres (2 hasta 1 296
paralelos distintos; si no, 3). Se reproducen las rarezas de JS: claves del prototipo
en ``p in ids``, ``parseInt(x, 36)``, ``substr`` en unidades UTF-16 y más de 46 656
paralelos (el código sale con 4 caracteres y la decodificación da otra fotografía).
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

from motor.formato import ESPACIO_JS, cortar_js, largo_js, numero_js, texto_js
from motor.objeto_js import PROTOTIPO, clave_js, en_objeto, leer, recorrer_js, verdadero

_DIGITOS_36 = "0123456789abcdefghijklmnopqrstuvwxyz"
_PARSE_INT_36 = re.compile(r"(?:" + ESPACIO_JS + r")*([+-]?)([0-9A-Za-z]*)")


def _base36(n: int) -> str:
    """``n.toString(36)`` para un entero ≥ 0."""
    if n == 0:
        return "0"
    cifras = []
    while n:
        n, r = divmod(n, 36)
        cifras.append(_DIGITOS_36[r])
    return "".join(reversed(cifras))


def _filas(fotografia: object) -> list[list[Any]]:
    """La fotografía y cada fila recorridas con ``length`` (``recorrer_js``).

    Un dict «array-like» cuenta (pendiente R2-H4, cerrado el 2026-12-11). Con uno cuyo
    ``length`` no es un entero, ``new Array(fotografia.length)`` da otra cosa en JS (un
    texto) o lanza ``RangeError`` (un decimal): el motor lanza ``NotImplementedError``.
    Una fila ``None`` lanza ``TypeError``, como en JS.
    """
    if isinstance(fotografia, Mapping):
        n = leer({clave_js(k): v for k, v in fotografia.items()}, "length")
        if n is not None and (isinstance(n, bool) or not isinstance(n, int)):
            raise NotImplementedError(f"fotografía array-like con length {n!r}")
    return [recorrer_js(f) for f in recorrer_js(fotografia)]


def _unir(lista: Sequence[Any]) -> str:
    """``lista.join(",")``: ``null`` se escribe vacío."""
    return ",".join("" if x is None else texto_js(x) for x in lista)


def codificar_fotografia(fotografia: Sequence[object]) -> str:
    """Fotografía → texto PF1.

    Ejemplo (runTestsPF): ``[["ICI1111-01", "ICI2222-02"], [], ["FIN100-14-06"]]`` →
    ``"PF1;2;3;ICI1111-01,ICI2222-02,FIN100-14-06\\n0001,,02"``.

    Un paralelo que es clave de ``Object.prototype`` (``constructor``) ya «está» en
    ``ids``: no entra en la lista y su código es el texto de la función, como en JS.

    Origen: PF_Todo.gs › pfCodificarFotografia_
    """
    filas_alumnos = _filas(fotografia)
    ids: dict[str, int] = {}
    lista: list[Any] = []
    for f in filas_alumnos:
        for p in f:
            k = clave_js(p)
            if not en_objeto(k, ids):
                ids[k] = len(lista)
                lista.append(p)
    ancho = 2 if len(lista) <= 1296 else 3
    relleno = "00" if ancho == 2 else "000"
    filas: list[str] = []
    for f in filas_alumnos:
        partes = []
        for p in f:
            k = clave_js(p)
            cod = _base36(ids[k]) if k in ids else PROTOTIPO[k]  # función.toString(36) = su texto
            partes.append(cortar_js(relleno, largo_js(cod)) + cod)
        filas.append("".join(partes))
    return f"PF1;{ancho};{len(filas_alumnos)};{_unir(lista)}\n" + ",".join(filas)


def _entero_o_infinito(x: float) -> float:
    """ToIntegerOrInfinity de JS: ``NaN`` → 0; ±∞ igual; si no, sin decimales hacia 0."""
    if math.isnan(x):
        return 0
    return x if math.isinf(x) else math.trunc(x)


def _substr(s: str, inicio: float, largo: float) -> str:
    """``s.substr(inicio, largo)`` de JS, en unidades UTF-16."""
    n = largo_js(s)
    a = _entero_o_infinito(inicio)
    a = max(n + a, 0) if a < 0 else min(a, n)
    cuantos = min(max(_entero_o_infinito(largo), 0), n - a)
    return cortar_js(s, int(a), int(a + cuantos)) if cuantos > 0 else ""


def _parse_int_36(s: str) -> float:
    """``parseInt(s, 36)`` de JS: espacios iniciales, signo y el prefijo válido más largo.

    Sin ningún dígito válido da ``NaN`` (``int(s, 36)`` de Python lanzaría).
    """
    m = _PARSE_INT_36.match(s)
    if m is None or not m.group(2):
        return math.nan
    valor = int(m.group(2), 36)
    return -valor if m.group(1) == "-" else valor


def _indice_utf16(s: str, buscado: str) -> int:
    """``s.indexOf(buscado)`` de JS (unidades UTF-16; −1 si no está)."""
    pos = s.find(buscado)
    return -1 if pos < 0 else largo_js(s[:pos])


def decodificar_fotografia(texto: object) -> list[list[str]] | None:
    """Texto PF1 → fotografía, o ``None`` si el texto no se acepta (``null`` en JS).

    Un valor falso, una lista o un texto que no empieza con ``PF1;`` → ``None``; otro
    valor que no es texto lanza ``TypeError`` (``.slice is not a function`` en JS).
    ``None`` también si el número de filas no es el de la cabecera o si un código no
    corresponde a un paralelo. ``[]`` no vuelve: su texto tiene una fila vacía.

    Origen: PF_Todo.gs › pfDecodificarFotografia_
    """
    if not verdadero(texto):
        return None
    if isinstance(texto, (list, tuple)):
        return None  # lista.slice(0, 4) es una lista, nunca igual a "PF1;"
    if not isinstance(texto, str):
        raise TypeError("texto.slice is not a function")
    if cortar_js(texto, 0, 4) != "PF1;":
        return None
    salto = _indice_utf16(texto, "\n")
    cab = cortar_js(texto, 4, salto).split(";")
    ancho = numero_js(cab[0])
    n = numero_js(cab[1]) if len(cab) > 1 else math.nan
    lista = ";".join(cab[2:]).split(",")
    filas = cortar_js(texto, salto + 1).split(",")
    if len(filas) != n:
        return None
    fotografia: list[list[str]] = []
    for f in filas:
        largo, j, alumno = largo_js(f), 0.0, []
        while j < largo:
            i = _parse_int_36(_substr(f, j, ancho))
            if math.isnan(i) or i != int(i) or not 0 <= i < len(lista):
                return None  # lista[i] es undefined
            alumno.append(lista[int(i)])
            j += ancho
        fotografia.append(alumno)
    return fotografia
