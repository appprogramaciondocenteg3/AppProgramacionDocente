"""Catálogo, ocupación: alumnos simulados por paralelo y conteos por bloque.

HANDOFF §4.2 y §5.2. Las cifras son alumnos simulados (no divididas por las réplicas).
``(x || 0) + signo`` de JS se reproduce también con claves del prototipo
(``"constructor"`` → ``"function Object() { [native code] }1"``; SPEC catalogo-grilla, P-01).
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Iterable, Mapping, MutableMapping, MutableSequence, Sequence
from typing import Any

from motor.constantes import TOTAL_BLOQUES
from motor.formato import numero_js, texto_js
from motor.objeto_js import clave_js, leer, ordenar_claves, verdadero

Ocupacion = dict[Any, Any]


def _mas(x: Any, signo: Any) -> Any:
    """``x + signo`` de JS: un texto concatena; undefined (``None``) da ``NaN``."""
    if x is None:
        return math.nan
    if isinstance(x, str):
        return x + texto_js(signo)
    if isinstance(x, bool):
        x = int(x)
    return x + signo


def _sumar(ocupacion: MutableMapping[Any, Any], paralelo: object, signo: Any) -> None:
    """``ocupacion[p] = (ocupacion[p] || 0) + signo``."""
    k = clave_js(paralelo)
    actual = leer(ocupacion, k)
    valor = _mas(actual if verdadero(actual) else 0, signo)
    if k != "__proto__":  # JS ignora asignar un valor que no es objeto a __proto__
        ocupacion[k] = valor


def ocupacion_desde_fotografia(fotografia: Iterable[Iterable[object] | None]) -> Ocupacion:
    """Alumnos por paralelo según la fotografía, en orden de primera aparición.

    Origen: PF_Todo.gs › pfOcupacionDesdeFotografia_
    """
    ocupacion: Ocupacion = {}
    for lista in fotografia:
        for p in lista or []:
            _sumar(ocupacion, p, 1)
    return ordenar_claves(ocupacion)


def ocupacion_completa(catalogo: Mapping[str, Any], fotografia: Iterable[Iterable[object] | None]) -> Ocupacion:
    """Alumnos por paralelo, con los del catálogo que no tienen a nadie en 0.

    Es lo que se escribe en la columna de estimación: un paralelo sin alumnos muestra 0.

    Origen: PF_Todo.gs › pfOcupacionCompleta_
    """
    ocupacion: Ocupacion = {}
    for p in catalogo["paralelos"]:
        k = clave_js(p)
        if k != "__proto__":
            ocupacion[k] = 0
    for p, n in ocupacion_desde_fotografia(fotografia).items():
        ocupacion[p] = n
    return ordenar_claves(ocupacion)


def cambiar_ocupacion(ocupacion: MutableMapping[Any, Any], paralelos: Iterable[object], signo: Any) -> None:
    """Suma ``signo`` a cada paralelo, en el sitio (las claves quedan en el orden de JS).

    Origen: PF_Todo.gs › pfCambiarOcupacion_
    """
    for p in paralelos:
        _sumar(ocupacion, p, signo)
    ordenada = ordenar_claves(ocupacion)
    ocupacion.clear()
    ocupacion.update(ordenada)


def ceros(n: int) -> list[int]:
    """Lista de ``n`` ceros. ``n`` negativo o no entero lanza ``ValueError`` (RangeError en JS).

    Origen: PF_Todo.gs › pfCeros_
    """
    if isinstance(n, bool) or not isinstance(n, numbers.Real) or n != int(n) or not 0 <= n < 2**32:
        raise ValueError(f"Invalid array length: {n!r}")
    return [0] * int(n)


def sumar_bloques(conteos: MutableSequence[Any], bloques: Sequence[object] | None, signo: Any) -> None:
    """Suma ``signo`` en cada bloque 0–34 de ``conteos``, en el sitio; salta los demás.

    ``None`` no hace nada. Un bloque como ``"5"`` cuenta como 5, igual que en JS; uno no
    entero (``2.5``) o ``NaN`` se salta (en JS crea una propiedad que no se ve en el JSON).

    Origen: PF_Todo.gs › pfSumarBloques_
    """
    if not verdadero(bloques):
        return
    for b in bloques:  # type: ignore[union-attr]
        n = b if isinstance(b, numbers.Real) and not isinstance(b, bool) else numero_js(b)
        if not (0 <= n < TOTAL_BLOQUES):
            continue
        clave = clave_js(b)
        if isinstance(clave, str):
            if not clave.isascii() or not clave.isdigit() or (clave != "0" and clave.startswith("0")):
                continue
            clave = int(clave)
        if not isinstance(clave, int):
            continue
        if clave >= len(conteos):
            conteos.extend([None] * (clave + 1 - len(conteos)))
        conteos[clave] = _mas(conteos[clave], signo)
