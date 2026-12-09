"""Acceso a los resultados esperados del código antiguo (fixtures/esperados/).

Los genera ``node tools/paridad/generar_esperados.mjs``. Las pruebas de paridad exigen igualdad exacta.
"""

import dataclasses
import json
from functools import cache
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[2]
ESPERADOS = RAIZ / "fixtures" / "esperados"
FIXTURES = RAIZ / "fixtures"


@cache
def esperados(nombre: str) -> Any:
    """Carga ``fixtures/esperados/<nombre>.json`` (una vez por sesión de pytest)."""
    return json.loads((ESPERADOS / f"{nombre}.json").read_text(encoding="utf-8"))


@cache
def escenario(nombre: str) -> Any:
    """Carga un escenario en formato neutro de ``fixtures/<nombre>.json``."""
    return json.loads((FIXTURES / f"{nombre}.json").read_text(encoding="utf-8"))


def _camel(nombre: str) -> str:
    primera, *resto = nombre.split("_")
    return primera + "".join(p[:1].upper() + p[1:] for p in resto)


def como_js(valor: Any) -> Any:
    """Dataclasses del dominio → la forma de los objetos del código antiguo, para comparar con los esperados.

    Los nombres pasan a camelCase y las claves enteras a texto, como en un objeto de JS serializado.
    """
    if dataclasses.is_dataclass(valor) and not isinstance(valor, type):
        return {_camel(f.name): como_js(getattr(valor, f.name)) for f in dataclasses.fields(valor)}
    if isinstance(valor, dict):
        return {str(k): como_js(v) for k, v in valor.items()}
    if isinstance(valor, list | tuple):
        return [como_js(v) for v in valor]
    return valor
