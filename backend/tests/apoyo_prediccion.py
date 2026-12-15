"""Ayudantes de las pruebas de la predicción (Sesión 14a).

Serializan con orden explícito, igual que ``tools/paridad/cargar-prediccion.js``: un dict
(Map u objeto de JS) es ``{"$obj": [[clave, valor]…]}`` y un conjunto, una lista.
"""

from __future__ import annotations

import math
from typing import Any

from motor.prediccion import Tomados


def ser(x: Any) -> Any:
    """Serialización con orden: dict → ``{"$obj": pares}``; lista → lista."""
    if isinstance(x, dict):
        return {"$obj": [[k, ser(v)] for k, v in x.items()]}
    if isinstance(x, (list, tuple)):
        return [ser(v) for v in x]
    if isinstance(x, float) and not math.isfinite(x):
        return None  # JSON.stringify escribe null para NaN e Infinity
    return x


def igual(a: Any, b: Any) -> bool:
    """Igualdad estricta y con orden: ``True`` no es ``1``; ``1`` y ``1.0`` sí son iguales."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return list(a) == list(b) and all(igual(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(igual(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b


def primera_diferencia(a: Any, b: Any, ruta: str = "") -> str | None:
    """Ruta y valores de la primera diferencia entre ``a`` y ``b`` (para el mensaje)."""
    if isinstance(a, dict) and isinstance(b, dict):
        if list(a) != list(b):
            return f"{ruta}: claves {list(a)} != {list(b)}"
        for k in a:
            d = primera_diferencia(a[k], b[k], f"{ruta}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list) and isinstance(b, list):
        for i, (x, y) in enumerate(zip(a, b)):
            d = primera_diferencia(x, y, f"{ruta}[{i}]")
            if d:
                return d
        return None if len(a) == len(b) else f"{ruta}: largo {len(a)} != {len(b)}"
    return None if igual(a, b) else f"{ruta}: {a!r} != {b!r}"


def afirmar_igual(obtenido: Any, esperado: Any) -> None:
    assert igual(obtenido, esperado), "difiere del código antiguo en " + str(primera_diferencia(obtenido, esperado))


def ser_lectura(lec: dict[str, Any]) -> Any:
    """Lo que devuelve ``leer_mallas``, con ``todasClaves`` como lista."""
    d = dict(lec)
    d["todasClaves"] = list(lec["todasClaves"])
    return ser(d)


def ser_fila(f: Tomados) -> dict[str, Any]:
    """Una fila simulada como la serializa ``serializarFila`` de cargar-prediccion.js."""
    return {
        "siglas": list(f.siglas),
        "viaHom": None if f.via_hom is None else list(f.via_hom),
        "reprobados": None if f.reprobados is None else list(f.reprobados),
    }
