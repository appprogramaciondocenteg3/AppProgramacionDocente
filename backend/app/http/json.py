"""Resultados del motor → JSON: nombres en camelCase, claves enteras como texto, conjuntos ordenados."""

import dataclasses
import math
from collections.abc import Mapping
from typing import Any


def camel(nombre: str) -> str:
    primera, *resto = nombre.split("_")
    return primera + "".join(p[:1].upper() + p[1:] for p in resto)


def a_json(valor: Any) -> Any:
    if dataclasses.is_dataclass(valor) and not isinstance(valor, type):
        return {camel(f.name): a_json(getattr(valor, f.name)) for f in dataclasses.fields(valor)}
    if isinstance(valor, Mapping):
        return {str(k): a_json(v) for k, v in valor.items()}
    if isinstance(valor, set | frozenset):
        return [a_json(v) for v in sorted(valor)]
    if isinstance(valor, list | tuple):
        return [a_json(v) for v in valor]
    if isinstance(valor, float) and not math.isfinite(valor):
        return None
    return valor
