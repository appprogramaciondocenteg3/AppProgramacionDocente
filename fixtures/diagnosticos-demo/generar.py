"""Genera planilla.xlsx: la planilla INVENTADA de importacion-a con más diagnósticos.

Sirve para ver la pantalla Diagnósticos (Sesión 16f, specs/interfaz-diagnosticos) con algo en
cada sección: choques de malla con y sin alternativa, la sala A3 pedida dos veces en un
bloque y una sala con sobrecupo. Ningún dato es real.

Uso (desde la raíz del repositorio, con el entorno del backend):
    backend/.venv/bin/python fixtures/diagnosticos-demo/generar.py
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

    def clase(fila_hoja: int, k: int, curso: str, actividad: str = "CATEDRA", profesores: str = "",
              sala: object = None, est: object = 20) -> None:
        f = filas[fila_hoja - 1]
        c = a._sala(k)
        nombre = sala if sala is not None else ("Sala grande" if k == 3 else filas[0][c])
        f[c:c + 5] = [curso, actividad, profesores, nombre, est]

    # Lu 13 - 14: dos asignaturas del semestre 1 de ICI a la vez, las dos con otro paralelo.
    clase(9, 0, "AAA1001-2", profesores="ANA PEREZ", est=55)  # 55 en una sala de 40: sobrecupo
    clase(9, 2, "KKK1101-1", profesores="DANIEL SOTO")
    # Mi 7 - 8: del semestre 3, y CCC3003 tiene un solo paralelo: sin alternativa.
    clase(20, 0, "CCC3003-1", profesores="EVA LUNA", sala="A3*")
    clase(20, 2, "LLL3303-1", profesores="BRUNO DIAZ", sala="A3*")  # A3 pedida dos veces
    # Mi 9 - 10: KKK1101-2, para que tenga alternativa; Mi 11 - 12: LLL3303 también pide A3.
    clase(21, 0, "KKK1101-2", profesores="DANIEL SOTO")
    clase(22, 2, "LLL3303-1", "AYUDANTIA", sala="A3*")
    return filas


a.horarios = horarios
a.CURSOS += [
    ["NORMAL", "KKK1101", 1, "KKK1101-1", "Lógica Inventada", 4, "ICI", "DANIEL SOTO", "", 20, "", 1],
    ["NORMAL", "KKK1101", 2, "KKK1101-2", "Lógica Inventada", 4, "ICI", "DANIEL SOTO", "", 20, "", 1],
    ["NORMAL", "LLL3303", 1, "LLL3303-1", "Lenguajes Inventados", 4, "ICI", "BRUNO DIAZ", "", 20, "", 3],
]
a.ASIGNATURAS[-1:-1] = [
    ["KKK1101", "normal", "Lógica Inventada", 1, "", "ICI", "ICI", 2],
    ["LLL3303", "normal", "Lenguajes Inventados", 3, "", "ICI", "ICI", 1],
]
a.MALLAS += [
    ["Lógica Inventada", "KKK1101", 4, "", 1, "", "SI", "", "ICI", 0.8, 4, 0, 0, 0],
    ["Lenguajes Inventados", "LLL3303", 4, "", 3, "", "SI", "", "ICI", 0.7, 2, 2, 0, 0],
]
a.ALUMNOS += [
    ["X5", "INGENIERÍA CIVIL INFORMÁTICA", "101-2", "", "AAA1001, KKK1101", 0],
    ["X6", "INGENIERÍA CIVIL INFORMÁTICA", "101-2", "", "AAA1001, KKK1101, BBB2002", 0],
    ["X7", "INGENIERÍA CIVIL INFORMÁTICA", "101-2", "", "CCC3003, LLL3303", 0],
    ["X8", "INGENIERÍA CIVIL INFORMÁTICA", "101-2", "", "CCC3003, LLL3303, AAA1001", 0],
]

if __name__ == "__main__":
    destino = AQUI / "planilla.xlsx"
    a.guardar(destino)
    print(f"Escrito {destino}")
