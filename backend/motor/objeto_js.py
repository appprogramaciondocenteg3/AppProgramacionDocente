"""Semántica de los objetos de JS que cambia resultados del código antiguo.

El original usa objetos planos como diccionarios. Tres detalles de JS cambian lo que
devuelve, y se reproducen aquí (specs/catalogo-grilla/SPEC.md, P-01):

- ``k in obj`` y ``obj[k]`` también encuentran las 12 claves de ``Object.prototype``
  (``constructor``, ``toString``…). Su valor se representa por su ``String()``, que es
  lo único que el original llega a usar (``0 + función`` → ``"0function Object() …"``).
- ``for…in`` y ``JSON.stringify`` recorren primero las claves de índice entero
  (``"0"``, ``"34"``), de menor a mayor, y después las demás en orden de inserción.
- ``lista.sort((x, y) => x - y)`` con ``NaN``: el comparador da ``NaN`` y V8 lo toma
  como «no menor»; el resultado depende de su algoritmo.
"""

from __future__ import annotations

import math
import numbers
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import cmp_to_key
from typing import Any

from motor.formato import cortar_js, largo_js, numero_js, texto_js, unidades_utf16

_NATIVA = "function {}() {{ [native code] }}"

# String() de cada propiedad de Object.prototype (V8: Node y Apps Script).
PROTOTIPO: Mapping[str, str] = {
    "constructor": _NATIVA.format("Object"),
    "__defineGetter__": _NATIVA.format("__defineGetter__"),
    "__defineSetter__": _NATIVA.format("__defineSetter__"),
    "hasOwnProperty": _NATIVA.format("hasOwnProperty"),
    "__lookupGetter__": _NATIVA.format("__lookupGetter__"),
    "__lookupSetter__": _NATIVA.format("__lookupSetter__"),
    "isPrototypeOf": _NATIVA.format("isPrototypeOf"),
    "propertyIsEnumerable": _NATIVA.format("propertyIsEnumerable"),
    "toString": _NATIVA.format("toString"),
    "valueOf": _NATIVA.format("valueOf"),
    "__proto__": "[object Object]",
    "toLocaleString": _NATIVA.format("toLocaleString"),
}

_INDICE = re.compile(r"0|[1-9][0-9]*")
_MAX_INDICE = 2**32 - 1


def clave_js(k: object) -> str:
    """Clave de propiedad de JS (``ToPropertyKey``): siempre texto, como en JS.

    ``5`` y ``"5"`` son la misma clave (revisión de la Sesión 5, H1); un ``int`` como
    clave haría de ellas dos claves distintas en Python.
    """
    return texto_js(k)


def _indice(k: object) -> int | None:
    """Valor numérico si ``k`` es una clave de índice entero de JS; si no, ``None``.

    Se mira la clave de JS (``clave_js``): ``5.0`` y ``-0.0`` son ``"5"`` y ``"0"``
    (tercera revisión de la Sesión 5, H9).
    """
    if isinstance(k, int) and not isinstance(k, bool):
        return k if 0 <= k < _MAX_INDICE else None
    s = k if isinstance(k, str) else clave_js(k)
    if _INDICE.fullmatch(s):
        n = int(s)
        return n if n < _MAX_INDICE else None
    return None


def ordenar_claves(d: Mapping[Any, Any]) -> dict[Any, Any]:
    """Dict nuevo con las claves en el orden de ``for…in`` de JS.

    Conserva las claves de ``d`` tal cual (``int`` o texto); solo cambia el orden.
    """
    indices = sorted(((n, k) for k in d if (n := _indice(k)) is not None), key=lambda par: par[0])
    resto = [k for k in d if _indice(k) is None]
    return {k: d[k] for k in [k for _, k in indices] + resto}


def pares_for_in(x: object) -> list[tuple[str, Any]]:
    """``for (var k in x)`` con su valor ``x[k]``, para un valor que llega de la configuración.

    Un dict, en el orden de JS; una lista, sus índices (``"0"``, ``"1"``…); un texto,
    los de sus unidades UTF-16; otra cosa (número, bool, ``None``), nada. Segunda
    revisión de la Sesión 5 (H5): antes se suponía que siempre era un dict.
    """
    if isinstance(x, Mapping):
        return [(clave_js(k), v) for k, v in ordenar_claves(x).items()]
    if isinstance(x, (list, tuple)):
        return [(str(i), v) for i, v in enumerate(x)]
    if isinstance(x, str):
        return [(str(i), cortar_js(x, i, i + 1)) for i in range(largo_js(x))]
    return []


def en_objeto(k: object, d: Mapping[Any, Any]) -> bool:
    """``k in obj`` para un objeto plano de JS."""
    return k in d or k in PROTOTIPO


def leer(d: Mapping[Any, Any], k: object) -> Any:
    """``obj[k]``: el valor propio; el ``String()`` del prototipo; o ``None`` (undefined)."""
    if k in d:
        return d[k]
    return PROTOTIPO.get(k) if isinstance(k, str) else None


def verdadero(x: object) -> bool:
    """Veracidad de JS: ``None``, ``False``, 0, ``NaN`` y ``""`` son falsos; listas y dicts vacíos, no."""
    if x is None or isinstance(x, bool):
        return bool(x)
    if isinstance(x, numbers.Real):
        return not (x == 0 or math.isnan(x))
    if isinstance(x, str):
        return x != ""
    return True


def ordenar_numeros(valores: Iterable[float]) -> list[float]:
    """``lista.sort((x, y) => x - y)`` de V8, también con ``NaN``.

    Sin ``NaN`` basta ``sorted``. Con ``NaN`` el resultado depende del algoritmo de
    V8, que se reproduce (comprobado en Node 26 registrando las comparaciones; ver
    tests/test_objeto_js.py). El comparador da ``NaN``, que nunca es «menor que 0»:
    - hasta 7 elementos, inserción binaria desde el segundo;
    - de 8 a 63, TimSort: una corrida inicial (si baja, se invierte; una bajante se
      corta también en un NaN) y luego inserción
      binaria del resto.
    Con 64 o más y ``NaN`` lanza ``NotImplementedError``: un paralelo tiene a lo sumo
    35 bloques más 60 claves raras, y nunca se ha visto.
    """
    a = list(valores)
    if not any(isinstance(x, float) and math.isnan(x) for x in a):
        return sorted(a)
    n = len(a)
    if n >= 64:
        raise NotImplementedError("sort de V8 con NaN y 64 o más elementos")
    corrida = 1
    if n >= 8:
        # CountAndMakeRun: order = actual - anterior. Baja si order < 0. La corrida
        # bajante se corta si no order < 0 (NaN corta); la subiente, si order < 0
        # (NaN no corta).
        corrida = 2
        descendente = a[1] - a[0] < 0
        anterior = a[1]
        for actual in a[2:]:
            order = actual - anterior
            if (not order < 0) if descendente else (order < 0):
                break
            anterior = actual
            corrida += 1
        if descendente:
            a[:corrida] = a[:corrida][::-1]
    # BinaryInsertionSort desde el final de la corrida.
    for inicio in range(corrida, n):
        pivote = a[inicio]
        izq, der = 0, inicio
        while izq < der:
            medio = izq + ((der - izq) >> 1)
            if pivote - a[medio] < 0:
                der = medio
            else:
                izq = medio + 1
        a[izq + 1 : inicio + 1] = a[izq:inicio]
        a[izq] = pivote
    return a


def ordenar_v8(valores: Iterable[Any], comparador: Callable[[Any, Any], float],
               total: bool = True) -> list[Any]:
    """``lista.sort(comparador)`` de V8: lo mismo que ``ordenar_numeros``, con cualquier comparador.

    Hasta 63 elementos reproduce el algoritmo de V8 (corrida inicial e inserción binaria;
    ver ``ordenar_numeros``), también con un comparador que da ``NaN`` o que no es
    consistente. Con 64 o más usa ``sorted``, que da lo mismo que V8 solo si el
    comparador es un orden consistente: quien llama lo declara con ``total``; si es
    ``False``, lanza ``NotImplementedError``.
    """
    a = list(valores)
    n = len(a)
    if n >= 64:
        if not total:
            raise NotImplementedError("sort de V8 con un comparador no consistente y 64 o más elementos")

        def _signo(x: Any, y: Any) -> int:
            r = comparador(x, y)
            return -1 if r < 0 else (1 if r > 0 else 0)

        return sorted(a, key=cmp_to_key(_signo))
    corrida = 1
    if n >= 8:
        corrida = 2
        descendente = comparador(a[1], a[0]) < 0
        anterior = a[1]
        for actual in a[2:]:
            order = comparador(actual, anterior)
            if (not order < 0) if descendente else (order < 0):
                break
            anterior = actual
            corrida += 1
        if descendente:
            a[:corrida] = a[:corrida][::-1]
    for inicio in range(corrida, n):
        pivote = a[inicio]
        izq, der = 0, inicio
        while izq < der:
            medio = izq + ((der - izq) >> 1)
            if comparador(pivote, a[medio]) < 0:
                der = medio
            else:
                izq = medio + 1
        a[izq + 1 : inicio + 1] = a[izq:inicio]
        a[izq] = pivote
    return a


def cortar_lista_js(lista: Sequence[Any], fin: object) -> list[Any]:
    """``lista.slice(0, fin)`` de JS: ``fin`` pasa por ``Number()`` y se trunca.

    Negativo cuenta desde el final; ``NaN`` es 0; ``Infinity``, todo.
    """
    n = len(lista)
    f = numero_js(fin)
    if math.isnan(f):
        return []
    if math.isinf(f):
        return list(lista) if f > 0 else []
    k = int(f)  # trunca hacia 0, como ToIntegerOrInfinity
    k = max(n + k, 0) if k < 0 else min(k, n)
    return list(lista[:k])


# ``for (k = 0; k < x.length; k++) x[k]`` y ``x[i]`` con lo que llegue de fuera
# (segunda revisión de la Sesión 8, R2-H4; pendiente cerrado el 2026-12-11).

_MAX_LARGO = 2**32


def largo_valor_js(x: object) -> float:
    """``x.length`` como número: una lista o un texto (UTF-16), su largo; un dict, su
    clave ``"length"`` pasada por ``Number()``; otro valor, ``NaN`` (undefined).
    ``null.length`` lanza ``TypeError``, como JS."""
    if x is None:
        raise TypeError("Cannot read properties of null (reading 'length')")
    if isinstance(x, (list, tuple)):
        return len(x)
    if isinstance(x, str):
        return largo_js(x)
    if isinstance(x, Mapping):
        claves = {clave_js(k): v for k, v in x.items()}
        return numero_js(claves["length"]) if "length" in claves else math.nan
    return math.nan


def recorrer_js(x: object) -> list[Any]:
    """Los elementos que da ``for (k = 0; k < x.length; k++) x[k]``.

    Una lista, sus elementos; un texto, sus unidades UTF-16; un dict «array-like», sus
    claves ``"0"``, ``"1"``… mientras ``k < length`` (``"3"`` da 3; 2,5 da 3; ``NaN``
    ninguno); un número, un bool o un dict sin ``length``, nada. ``null`` lanza
    ``TypeError``. Un índice que falta sería ``undefined``, que el motor no representa:
    lanza ``NotImplementedError`` (inalcanzable desde el catálogo).
    """
    if isinstance(x, (list, tuple)):
        return list(x)
    if isinstance(x, str):
        return [cortar_js(x, i, i + 1) for i in range(largo_js(x))]
    n = largo_valor_js(x)
    if not isinstance(x, Mapping) or not n > 0:
        return []
    if n > _MAX_LARGO:
        raise NotImplementedError(f"array-like con length {n!r}")
    claves = {clave_js(k): v for k, v in x.items()}
    cuenta = math.ceil(n)
    if any(str(k) not in claves for k in range(cuenta)):
        raise NotImplementedError("array-like con huecos (undefined)")
    return [claves[str(k)] for k in range(cuenta)]


def indice_js(x: object, i: int) -> Any:
    """``x[i]`` de JS con un índice entero ``i`` ≥ 0: un dict, su clave ``"i"`` (tenga o
    no ``length``); una lista, su elemento; un texto, su unidad UTF-16; fuera de rango u
    otro valor, ``None`` (undefined). ``null[i]`` lanza ``TypeError``."""
    if x is None:
        raise TypeError(f"Cannot read properties of null (reading '{i}')")
    if isinstance(x, Mapping):
        return leer({clave_js(k): v for k, v in x.items()}, str(i))
    if isinstance(x, (list, tuple)):
        return x[i] if i < len(x) else None
    if isinstance(x, str):
        return cortar_js(x, i, i + 1) if i < largo_js(x) else None
    return None


# --- === y JSON.stringify (Sesión 9) ---


def igual_estricto(a: object, b: object) -> bool:
    """``a === b`` para texto, número, bool y ``None``: un bool nunca es igual a un número
    (en Python ``True == 1``) y ``NaN`` no es igual a nada."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, numbers.Real) and isinstance(b, numbers.Real):
        return a == b
    return type(a) is type(b) and a == b


_ESCAPES_JSON = {0x22: '\\"', 0x5C: "\\\\", 0x08: "\\b", 0x0C: "\\f", 0x0A: "\\n", 0x0D: "\\r", 0x09: "\\t"}


def _texto_json(s: str) -> str:
    """Un texto como lo escribe ``JSON.stringify`` (ES2019): comillas, barras, controles y
    sustitutos sueltos escapados (``\\ud800``, hex en minúscula); lo demás, tal cual."""
    u = unidades_utf16(s)
    salida = ['"']
    i = 0
    while i < len(u):
        c = u[i]
        if 0xD800 <= c <= 0xDBFF and i + 1 < len(u) and 0xDC00 <= u[i + 1] <= 0xDFFF:
            salida.append(chr(0x10000 + ((c - 0xD800) << 10) + (u[i + 1] - 0xDC00)))
            i += 2
            continue
        if c in _ESCAPES_JSON:
            salida.append(_ESCAPES_JSON[c])
        elif c < 0x20 or 0xD800 <= c <= 0xDFFF:
            salida.append(f"\\u{c:04x}")
        else:
            salida.append(chr(c))
        i += 1
    salida.append('"')
    return "".join(salida)


def stringify_js(x: object) -> str:
    """``JSON.stringify(x)`` de JS para dicts, listas, texto, números, bool y ``None``.

    Claves en el orden de JS (``ordenar_claves``), números como ``String()`` de JS y
    ``NaN``/±∞ como ``null``. Otro tipo lanza ``TypeError``. El motor no puede importar
    ``json`` (test_motor_puro); además, ``json.dumps`` no escapa los sustitutos sueltos.
    """
    if x is None:
        return "null"
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, numbers.Real):
        return texto_js(x) if math.isfinite(numero_js(x)) else "null"
    if isinstance(x, str):
        return _texto_json(x)
    if isinstance(x, (list, tuple)):
        return "[" + ",".join(stringify_js(v) for v in x) + "]"
    if isinstance(x, Mapping):
        return "{" + ",".join(_texto_json(clave_js(k)) + ":" + stringify_js(v)
                              for k, v in ordenar_claves(x).items()) + "}"
    raise TypeError(f"stringify_js no admite {type(x).__name__}")
