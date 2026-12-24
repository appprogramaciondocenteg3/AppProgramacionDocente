"""Guardar, listar y quitar los alumnos de un periodo en ``datos.db`` (Sesión BD2, specs/alumnos-periodo/SPEC.md).

El RUT y el promedio se escriben solo en ``t_alumnos`` (V-26). Un error de SQLite nombra columnas, nunca valores.
"""

from __future__ import annotations

import re
import sqlite3
from typing import Any

from app.escenarios.modelo import ErrorEscenario, utf8
from app.escenarios.servicio import ahora
from app.historico.base import Base
from app.historico.servicio import legible
from app.historico.volcado import carrera_de_malla
from app.importacion.alumnos import Alumno

_PERIODO = re.compile(r"[0-9]{4}-[12]")
# Las que apuntan a otra, primero: es el orden para borrar.
_TABLAS = ("t_alumno_no_aprobadas", "t_alumno_cursa", "t_alumnos", "t_alumnos_cargas")


def validar_periodo(periodo: str) -> None:
    if not _PERIODO.fullmatch(periodo):
        raise ErrorEscenario(422, "periodo_invalido", "El periodo es el que cursan los alumnos, y se escribe con el año y el "
                                                      "semestre: 2027-1 o 2027-2.")


def validar_contra_planilla(periodo: str, planifica: str | None) -> None:
    """La hoja ALUMNOS de la planilla de un periodo dice lo que se cursa antes de ese periodo."""
    if planifica and periodo >= planifica:
        raise ErrorEscenario(422, "periodo_no_calza", f"Esta planilla planifica {planifica}: sus alumnos cursan un periodo "
                                                      "anterior. Indica el periodo que cursan.")


def _borrar(con: sqlite3.Connection, periodo: str) -> None:
    for tabla in _TABLAS:
        con.execute(f"DELETE FROM {tabla} WHERE periodo = ?", (periodo,))


class Alumnos:
    def __init__(self, base: Base) -> None:
        self.base = base  # la misma de ``Historico``: un solo candado para escribir

    def guardar(self, periodo: str, alumnos: list[Alumno], huella: str, reemplazar: bool) -> dict[str, Any]:
        """Una sola carga por periodo: si ya hay, 409 o, con ``reemplazar``, queda solo la nueva."""
        numerados = list(enumerate(alumnos, 1))
        with legible(), self.base.escribir() as con:
            hay = con.execute("SELECT 1 FROM t_alumnos_cargas WHERE periodo = ?", (periodo,)).fetchone() is not None
            if hay and not reemplazar:
                raise ErrorEscenario(409, "periodo_con_alumnos", f"El periodo {periodo} ya tiene alumnos cargados. Para "
                                     "cambiarlos por los de este archivo, indica que los reemplace.")
            _borrar(con, periodo)
            con.execute("INSERT INTO t_alumnos_cargas (periodo, cargada, huella_archivo) VALUES (?, ?, ?)",
                        (periodo, ahora(), huella))
            con.executemany(
                "INSERT INTO t_alumnos (periodo, alumno, rut, malla, carrera, anio_ingreso, promedio_ponderado, "
                "opt_faltantes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [(periodo, n, a.rut, a.malla, a.malla and carrera_de_malla(a.malla), a.anio_ingreso, a.promedio,
                  a.opt_faltantes) for n, a in numerados])
            con.executemany(
                "INSERT INTO t_alumno_cursa (periodo, alumno, orden, asignatura, paralelo) VALUES (?, ?, ?, ?, ?)",
                [(periodo, n, orden, utf8(asignatura), paralelo and utf8(paralelo))
                 for n, a in numerados for orden, (asignatura, paralelo) in enumerate(a.cursa, 1)])
            con.executemany("INSERT INTO t_alumno_no_aprobadas (periodo, alumno, asignatura) VALUES (?, ?, ?)",
                            [(periodo, n, utf8(x)) for n, a in numerados for x in a.no_aprobadas])
        return {"periodo": periodo, "reemplaza": hay, "alumnos": len(alumnos), "sinRut": sum(a.rut is None for a in alumnos)}

    def cargas(self) -> list[dict[str, Any]]:
        """Qué periodos tienen alumnos, el más nuevo primero."""
        with legible(), self.base.leer() as con:
            filas = con.execute("SELECT c.periodo, c.cargada, COUNT(*) AS alumnos, COUNT(*) - COUNT(a.rut) AS sin_rut "
                                "FROM t_alumnos_cargas c JOIN t_alumnos a USING (periodo) "
                                "GROUP BY c.periodo ORDER BY c.periodo DESC").fetchall()
        return [{"periodo": f["periodo"], "cargada": f["cargada"], "alumnos": f["alumnos"], "sinRut": f["sin_rut"]}
                for f in filas]

    def quitar(self, periodo: str) -> dict[str, Any]:
        with legible(), self.base.escribir() as con:
            n = con.execute("SELECT COUNT(*) FROM t_alumnos WHERE periodo = ?", (periodo,)).fetchone()[0]
            if not n:
                raise ErrorEscenario(404, "alumnos_no_encontrados", "Ese periodo no tiene alumnos cargados. Puede que alguien "
                                                                    "ya los haya quitado.")
            _borrar(con, periodo)
        return {"periodo": periodo, "alumnos": n}
