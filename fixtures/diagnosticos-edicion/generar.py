"""Genera planilla.xlsx: la planilla INVENTADA de diagnosticos-demo con algo que aplicar.

Sirve para probar los botones de edición de la pantalla Diagnósticos (Sesión 16f3,
specs/interfaz-diagnosticos-edicion): una clase en la sala del pool que cabe en una sala propia
libre y una sala más grande que baja el sobrecupo si dos clases intercambian sus salas. Ningún dato es real.

Uso (desde la raíz del repositorio, con el entorno del backend):
    backend/.venv/bin/python fixtures/diagnosticos-edicion/generar.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("generar_demo", AQUI.parent / "diagnosticos-demo" / "generar.py")
assert _spec and _spec.loader
demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo)
a = demo.a  # el módulo de importacion-a, ya con lo que agrega diagnosticos-demo

_horarios_demo = a.horarios


def horarios() -> list[list[object]]:
    filas = _horarios_demo()
    # LAB 1 pasa a capacidad 60: en Lu 13 - 14, AAA1001-02 (55 en IBC 2-C, de 40) y KKK1101-01
    # (20 en LAB 1) pueden intercambiar sus salas.
    filas[0][a._sala(2) + 1] = "capac: 60"
    # Vi 1 - 2 (fila 31): BBB2002-2 en la sala del pool, con IBC 2-C e IBC 2-B libres.
    f = filas[30]
    c = a._sala(3)
    f[c:c + 5] = ["BBB2002-2", "CATEDRA", "DANIEL SOTO", "PISCIS", 25]
    return filas


a.horarios = horarios

if __name__ == "__main__":
    destino = AQUI / "planilla.xlsx"
    a.guardar(destino)
    print(f"Escrito {destino}")
