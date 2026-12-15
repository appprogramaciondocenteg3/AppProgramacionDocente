"""Ayudantes de las pruebas de la importación (Sesión 13a): XLSX inventados en memoria."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from openpyxl import Workbook

RAIZ = Path(__file__).resolve().parents[2]
PLANILLA_A = RAIZ / "fixtures" / "importacion-a" / "planilla.xlsx"

MALLAS_MINIMA = [
    ["Clave", "Cr.", "Pre-requisitos", "Semestre", "Homologaciones", "SeDicta?", "Se Dicta Homologable?",
     "Carrera", "prob_aprob"],
    ["AAA1001", 4, "", 1, "", "SI", "", "ICI", 0.8],
]
ALUMNOS_MINIMA = [
    ["carrera", "codigo", "claves_cursando", "claves_no_aprobadas", "opt_faltantes"],
    ["INGENIERÍA CIVIL INFORMÁTICA", "101-2", "", "AAA1001", 0],
]


def grilla_minima(clases: dict[tuple[int, int], list[Any]] | None = None, salas: int = 2) -> list[list[Any]]:
    """HorariosYSalas con los 35 bloques; ``clases[(fila_hoja, sala)] = [curso, actividad, profesores]``."""
    fila1: list[Any] = ["", "", ""]
    fila2: list[Any] = ["", "", "Bloque"]
    for k in range(salas):
        fila1 += [f"S{k + 1}", "capac: 30", "", "", ""]
        fila2 += ["Curso", "Actividad", "Profesores", "Sala", "Est"]
    filas = [fila1, fila2]
    for d in ("Lu", "Ma", "Mi", "Ju", "Vi"):
        for b in ("1 - 2", "3 - 4", "5 - 6", "7 - 8", "9 - 10", "11 - 12", "13 - 14"):
            filas.append([f"{d} {b}", "", b] + [""] * (5 * salas))
    for (fila, k), valores in (clases or {}).items():
        c = 3 + 5 * k
        filas[fila - 1][c:c + len(valores)] = valores
    return filas


def xlsx(hojas: dict[str, list[list[Any]]]) -> bytes:
    """Un XLSX en memoria con esas hojas, en ese orden."""
    wb = Workbook()
    wb.remove(wb.active)
    for nombre, filas in hojas.items():
        h = wb.create_sheet(nombre)
        for f in filas:
            h.append(f)
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


def planilla_minima(**cambios: list[list[Any]] | None) -> bytes:
    """Las 3 hojas obligatorias, mínimas; ``cambios`` reemplaza (o con ``None`` quita) hojas."""
    hojas: dict[str, list[list[Any]] | None] = {
        "HorariosYSalas": grilla_minima({(3, 0): ["AAA1001-1", "CATEDRA", ""]}),
        "MALLAS": MALLAS_MINIMA, "ALUMNOS": ALUMNOS_MINIMA,
    }
    hojas.update(cambios)
    return xlsx({k: v for k, v in hojas.items() if v is not None})
