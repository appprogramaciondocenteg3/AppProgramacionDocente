"""Acceso a los resultados esperados del código antiguo (fixtures/esperados/).

Los genera ``node tools/paridad/generar_esperados.mjs``. Las pruebas de paridad exigen igualdad exacta.
"""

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
