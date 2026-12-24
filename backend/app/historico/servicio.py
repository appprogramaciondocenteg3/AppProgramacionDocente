"""Archivar un escenario para un periodo, listar lo archivado y quitar una carga. specs/historico-base/SPEC.md
y, para quitar, specs/escenarios-lista/SPEC.md."""

from __future__ import annotations

import logging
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

_registro = logging.getLogger(__name__)
_PERIODO = re.compile(r"[0-9]{4}-[12]")


@contextmanager
def legible() -> Iterator[None]:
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
            with legible(), self.base.escribir() as con:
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
        with legible(), self.base.leer() as con:
            filas = con.execute("SELECT * FROM t_cargas ORDER BY periodo DESC, id DESC").fetchall()
        return [{"carga": f["id"], "periodo": f["periodo"], "vigente": bool(f["vigente"]), "archivada": f["archivada"],
                 "escenarioId": f["escenario"], "version": f["version_escenario"],
                 "conPrediccion": f["replicas"] is not None} for f in filas]

    def archivados(self) -> dict[str, list[dict[str, Any]]] | None:
        """Las cargas de cada escenario, para la lista de escenarios (Sesión BD6). ``None`` si no se pueden
        leer: un problema del histórico no deja a nadie sin la lista. No crea ``datos.db``."""
        if not self.base.archivo.exists():
            return {}
        try:
            cargas = self.cargas()
        except ErrorEscenario as e:
            _registro.error("historico_ilegible en la lista de escenarios: %s: %s", type(e.__cause__).__name__, e.__cause__)
            return None
        salida: dict[str, list[dict[str, Any]]] = {}
        for c in cargas:
            salida.setdefault(c["escenarioId"], []).append({k: c[k] for k in ("carga", "periodo", "vigente", "version")})
        return salida

    def quitar(self, carga: int) -> dict[str, Any]:
        """Borra una carga con todas sus filas. Si era la vigente, el periodo queda sin ninguna: la anterior
        no vuelve sola, porque pudo reemplazarse por estar mal."""
        with legible(), self.base.escribir() as con:
            fila = con.execute("SELECT * FROM t_cargas WHERE id = ?", (carga,)).fetchone()
            if fila is None:
                raise ErrorEscenario(404, "carga_no_encontrada", "No existe esa carga. Puede que alguien ya la haya quitado.")
            # Del esquema, para que una tabla nueva entre sola; la última creada primero, por las claves foráneas.
            tablas = con.execute("SELECT m.name FROM sqlite_schema m JOIN pragma_table_info(m.name) c ON c.name = 'carga' "
                                 "WHERE m.type = 'table' ORDER BY m.rowid DESC").fetchall()
            for (tabla,) in tablas:
                con.execute(f"DELETE FROM {tabla} WHERE carga = ?", (carga,))
            con.execute("DELETE FROM t_cargas WHERE id = ?", (carga,))
            queda = con.execute("SELECT MAX(id) FROM t_cargas WHERE periodo = ?", (fila["periodo"],)).fetchone()[0]
        vigente = bool(fila["vigente"])
        return {"carga": carga, "periodo": fila["periodo"], "eraVigente": vigente, "anterior": queda if vigente else None,
                "escenarioId": fila["escenario"], "version": fila["version_escenario"]}
