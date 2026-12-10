"""Apoyo de las pruebas del catálogo: la grilla de juguete de runTestsPF y el JSON de JS.

- ``pf_fixture()`` es ``pfFixture_`` (PF_Todo.gs:5648). Sus datos son inventados:
  salas S1 y S2, profesores ANA, BETO y CARLA, siglas ICI1111…ICI4444.
- ``json_js(x)`` da el texto de ``JSON.stringify`` para comparar con Node **con orden**:
  ``NaN`` e infinitos → ``null``, claves enteras → texto. ``==`` entre dicts de Python
  no mira el orden; estas pruebas sí deben mirarlo (R-CAT-03).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def pf_fixture() -> list[list[Any]]:
    """``pfFixture_()``: dos filas de encabezado, dos salas y la zona de disponibilidad."""
    vacio = ["", "", "", "", ""]

    def fila(dia, bloque, c1, c2, disp):
        return [dia, "", bloque] + c1 + c2 + [disp, "", "", "", ""]

    filas = [
        ["", "", "", "S1", "capac: 30", "", "", "", "S2", "capac: 30", "", "", "",
         "", "", "", "", ""],
        ["", "", "Bloque",
         "Curso", "Actividad", "Profesores", "Sala", "Est",
         "Curso", "Actividad", "Profesores", "Sala", "Est",
         "Disponibilidad", "Disponibilidad Agregados", "", "sigla", "profesor"],
        fila("Lu 1 - 2", "1 - 2", ["ICI1111-1", "CATEDRA", "ANA", "S1", 30], vacio, "A, B"),
        fila("Lu 3 - 4", "3 - 4", ["ICI2222-1", "CATEDRA", "BETO", "S1", 30], vacio, "A, B, C"),
        fila("Lu 9 - 10", "9 - 10", ["ICI3333-1", "CATEDRA", "CARLA", "S1", 30], vacio, "C"),
        fila("Vi 13 - 14", "13 - 14", ["ICI4444-1", "CATEDRA", "ANA", "S1", 30], vacio, "A"),
        fila("Ma 1 - 2", "1 - 2", vacio, ["ICI2222-2", "CATEDRA", "BETO", "S2", 30], "B"),
        fila("Mi 1 - 2", "1 - 2", vacio, vacio, "A, B, C"),
    ]
    tabla = [["A", "ANA"], ["B", "BETO"], ["C", "CARLA"]]
    for i, (sigla, nombre) in enumerate(tabla):
        filas[i + 2][16] = sigla
        filas[i + 2][17] = nombre
    return filas


def _plano(x: Any) -> Any:
    if isinstance(x, float):
        if not math.isfinite(x):
            return None
        if x.is_integer() and abs(x) < 1e21:  # JSON.stringify(8.0) es "8"
            return int(x)
    if isinstance(x, dict):
        return {str(k): _plano(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plano(v) for v in x]
    return x


def json_js(x: Any) -> str:
    """``JSON.stringify(x)`` (en forma canónica de Python) para comparar con lo de Node."""
    return json.dumps(_plano(x), ensure_ascii=False)


def a_js(x: Any) -> str:
    """Literal JS de un dato de Python, para meterlo en una expresión de ``legacy_js``."""
    return json.dumps(x, ensure_ascii=False)
