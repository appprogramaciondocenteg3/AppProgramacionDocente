"""Configuración común de las pruebas.

Las pruebas de paridad comparan el motor Python con el código antiguo de dos formas:

- ``esperado("G-01")`` lee ``tools/paridad/esperados/G-01.json`` (generado con
  ``node tools/paridad/generar-esperados.js``). Igualdad exacta, no aproximada.
- ``legacy_js(expresion)`` evalúa una expresión en ``PF_Todo.gs`` cargado con
  ``tools/paridad/cargar-legacy.js`` y devuelve su resultado en JSON. Si no hay
  ``node``, **falla**: los criterios del SPEC dependen de estas comparaciones.
  Para omitirlas a propósito (p. ej. una máquina sin Node), define
  ``PARIDAD_SIN_NODE=1``. Sirve para casos que no están en ``esperados/``.

El motor nunca lee estos archivos: solo las pruebas.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

import pytest

RAIZ = Path(__file__).resolve().parents[2]
ESPERADOS = RAIZ / "tools" / "paridad" / "esperados"
CARGAR_LEGACY = RAIZ / "tools" / "paridad" / "cargar-legacy.js"


@pytest.fixture(scope="session")
def esperado() -> Callable[[str], dict[str, Any]]:
    """Devuelve una función que carga ``esperados/<id>.json``."""

    def cargar(id_caso: str) -> dict[str, Any]:
        ruta = ESPERADOS / f"{id_caso}.json"
        with ruta.open(encoding="utf-8") as f:
            datos = json.load(f)
        assert datos["id"] == id_caso
        return datos

    return cargar


@pytest.fixture(scope="session")
def legacy_js() -> Callable[[str], Any]:
    """Evalúa ``expresion`` con el motor antiguo (``m`` = contexto de PF_Todo.gs)."""
    node = shutil.which("node")
    if node is None:
        if os.environ.get("PARIDAD_SIN_NODE") == "1":
            pytest.skip("PARIDAD_SIN_NODE=1: se omite la comparación en vivo con el código antiguo")
        pytest.fail(
            "node no está instalado: las comparaciones en vivo con PF_Todo.gs no pueden correr. "
            "Instala Node 18+ o define PARIDAD_SIN_NODE=1 para omitirlas a propósito."
        )

    def evaluar(expresion: str) -> Any:
        programa = (
            f"const m = require({json.dumps(str(CARGAR_LEGACY))}).cargarMotor();"
            f"const r = (function () {{ return {expresion}; }})();"
            "process.stdout.write(JSON.stringify(r));"
        )
        # El programa va por la entrada estándar: con ``-e``, una grilla grande pasa
        # el límite de largo de la línea de comandos de Windows (32 767 caracteres).
        salida = subprocess.run(
            [node, "-"],
            input=programa,
            capture_output=True,
            check=True,
            cwd=RAIZ,
            encoding="utf-8",
        )
        return json.loads(salida.stdout)

    return evaluar
