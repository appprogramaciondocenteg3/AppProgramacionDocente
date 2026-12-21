"""Genera planilla.xlsx: la planilla INVENTADA de importacion-a con un paralelo para «Invertir».

EEE5005-01 tiene cátedra y taller, y sus dos clases dicen «CARLA ROJAS, EVA LUNA»: la cátedra es de
CARLA ROJAS y el taller de EVA LUNA, así que el detalle ofrece «Invertir cátedra ↔ taller»
(Sesión 16j, specs/interfaz-ajustes). Ningún dato es real.

Uso (desde la raíz del repositorio, con el entorno del backend):
    backend/.venv/bin/python fixtures/ajustes-invertir/generar.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("generar_a", AQUI.parent / "importacion-a" / "generar.py")
assert _spec and _spec.loader
a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a)

_horarios_a = a.horarios
DOS = "CARLA ROJAS, EVA LUNA"


def horarios() -> list[list[object]]:
    filas = _horarios_a()
    # Fila 19 (Mi 5 - 6): el taller, en IBC 2-C. Fila 38 (Ma 3 - 4 repetido): la cátedra, en la del pool.
    for fila_hoja, k in ((19, 0), (38, 3)):
        c = a._sala(k)
        assert str(filas[fila_hoja - 1][c]).startswith("EEE5005"), "cambió importacion-a"
        filas[fila_hoja - 1][c + 2] = DOS
    return filas


a.horarios = horarios
a.CURSOS = [fila if fila[3] != "EEE5005-1" else [*fila[:7], DOS, *fila[8:]] for fila in a.CURSOS]

if __name__ == "__main__":
    destino = AQUI / "planilla.xlsx"
    a.guardar(destino)
    print(f"Escrito {destino}")
