"""Genera planilla.xlsx: la planilla INVENTADA de importacion-a con dos salas Génesis.

Sirve para ver «Génesis» en la pantalla (lista de salas, salas libres al mover o agregar, capa
«Génesis libres»): importacion-a no tiene ninguna sala con esa marca (Sesión 16j,
specs/interfaz-ajustes). Ningún dato es real.

Uso (desde la raíz del repositorio, con el entorno del backend):
    backend/.venv/bin/python fixtures/ajustes-genesis/generar.py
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


def horarios() -> list[list[object]]:
    filas = _horarios_a()
    # La marca va en la fila 1, en una celda de la sala que no es el nombre ni la capacidad.
    filas[0][a._sala(1) + 2] = "GENESIS"  # IBC 2-B, capacidad 40
    filas[0][a._sala(2) + 2] = "GENESIS"  # LAB 1, sin capacidad
    return filas


a.horarios = horarios

if __name__ == "__main__":
    destino = AQUI / "planilla.xlsx"
    a.guardar(destino)
    print(f"Escrito {destino}")
