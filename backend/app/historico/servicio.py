"""Archivar un escenario para un periodo y listar lo archivado. specs/historico-base/SPEC.md."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from app.escenarios.almacen import Almacen
from app.escenarios.modelo import ErrorEscenario, Escenario
from app.escenarios.servicio import ahora
from app.historico.base import Base
from app.historico.volcado import Fila, carga_de, filas_de

_PERIODO = re.compile(r"[0-9]{4}-[12]")


@contextmanager
def _legible() -> Iterator[None]:
    """Un error de SQLite como el 500 de la API; la causa queda en el registro, sin valores."""
    try:
        yield
    except sqlite3.Error as e:
        raise ErrorEscenario(500, "historico_ilegible", "El servidor no pudo leer o guardar el histórico.") from e


def _validar_periodo(periodo: str, e: Escenario) -> None:
    hoja = e.datos["hoja_asignaturas"]
    if hoja and hoja[-6:] != periodo:  # «Asignaturas2027-1» (listas.py › _HOJA_ASIGNATURAS)
        raise ErrorEscenario(422, "periodo_no_calza", f"La planilla de este escenario es del periodo {hoja[-6:]}, no {periodo}.")


def _insertar(con: sqlite3.Connection, tabla: str, fila: Fila) -> int:
    """Los nombres de tabla y de columna salen del código, nunca de los datos."""
    marcas = ", ".join("?" * len(fila))
    return con.execute(f"INSERT INTO {tabla} ({', '.join(fila)}) VALUES ({marcas})", tuple(fila.values())).lastrowid or 0


class Historico:
    def __init__(self, carpeta: str | Path) -> None:
        self.base = Base(carpeta)

    def archivar(self, almacen: Almacen, id_escenario: str, version: int, periodo: str) -> dict[str, Any]:
        """Vuelca el escenario tal como está y deja esa carga como la vigente del periodo. Solo lee el
        escenario; su candado impide que cambie mientras tanto."""
        if not _PERIODO.fullmatch(periodo):
            raise ErrorEscenario(422, "periodo_invalido", "El periodo se escribe con el año y el semestre: 2027-1 o 2027-2.")
        with almacen.cambio(id_escenario, version) as e:
            _validar_periodo(periodo, e)
            tablas = filas_de(e)
            with _legible(), self.base.escribir() as con:
                anterior = con.execute("SELECT id FROM t_cargas WHERE periodo = ? AND vigente = 1", (periodo,)).fetchone()
                con.execute("UPDATE t_cargas SET vigente = 0 WHERE periodo = ?", (periodo,))
                carga = _insertar(con, "t_cargas", {"periodo": periodo, "vigente": 1, "archivada": ahora(), **carga_de(e)})
                for tabla, filas in tablas.items():
                    for fila in filas:
                        _insertar(con, tabla, {"carga": carga, **fila})
        return {"carga": carga, "periodo": periodo, "reemplaza": None if anterior is None else anterior["id"],
                "conPrediccion": e.prediccion is not None,
                "filas": {t.removeprefix("t_"): len(filas) for t, filas in tablas.items()}}

    def cargas(self) -> list[dict[str, Any]]:
        """Todas, también las reemplazadas: por periodo, la más nueva primero."""
        with _legible(), self.base.leer() as con:
            filas = con.execute("SELECT * FROM t_cargas ORDER BY periodo DESC, id DESC").fetchall()
        return [{"carga": f["id"], "periodo": f["periodo"], "vigente": bool(f["vigente"]), "archivada": f["archivada"],
                 "escenarioId": f["escenario"], "version": f["version_escenario"],
                 "conPrediccion": f["replicas"] is not None} for f in filas]
