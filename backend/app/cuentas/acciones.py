"""Quién archivó, cargó, borró, quitó o compartió algo (V-15; Sesión BD6, specs/escenarios-lista/SPEC.md).

Va en ``app.db`` y nunca en ``datos.db``, que la consola muestra entera (A19). Solo lo ve un administrador.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, Literal

from app.cuentas.base import Base
from app.cuentas.modelo import Cuenta, ErrorCuenta

Accion = Literal["archivar", "borrar_escenario", "quitar_carga", "cargar_alumnos", "quitar_alumnos"]
AccionGuardada = Literal["compartir_ejecutar", "compartir_editar", "quitar_acceso", "borrar_guardada"]
ULTIMAS = 200
_registro = logging.getLogger(__name__)


def anotar_guardada(con: sqlite3.Connection, cuenta: Cuenta, accion: AccionGuardada, guardada: int,
                    para: int | None = None) -> None:
    """Sobre una consulta guardada (Sesión BD4), en la transacción de quien llama: también está en ``app.db``. Va su
    número y no su nombre: esto lo lee todo administrador, y las consultas son privadas."""
    con.execute("INSERT INTO acciones (fecha, cuenta, accion, guardada, para) VALUES (?, ?, ?, ?, ?)",
                (datetime.now(UTC).isoformat(timespec="seconds"), cuenta.id, accion, guardada, para))


class Acciones:
    def __init__(self, base: Base) -> None:
        self.base = base

    @contextmanager
    def anotar(self, cuenta: Cuenta, accion: Accion) -> Iterator[dict[str, Any]]:
        """Envuelve la acción: si no se puede anotar, no se hace, y si falla, no queda anotada.

        Entrega un dict donde se deja lo que se sabe de ella: ``escenario``, ``version``, ``carga``, ``periodo``.
        La acción ocurre fuera de ``app.db``: si esta falla justo al confirmar, ya está hecha, y el error lo dice.
        """
        detalle: dict[str, Any] = {}
        hecha = False
        try:
            with self.base.escribir() as con:
                fila = con.execute("INSERT INTO acciones (fecha, cuenta, accion) VALUES (?, ?, ?)",
                                   (datetime.now(UTC).isoformat(timespec="seconds"), cuenta.id, accion)).lastrowid
                yield detalle
                hecha = True
                con.execute("UPDATE acciones SET escenario = ?, version = ?, carga = ?, periodo = ? WHERE id = ?",
                            (*(detalle.get(k) for k in ("escenario", "version", "carga", "periodo")), fila))
        except sqlite3.Error as e:
            if not hecha:
                raise
            _registro.error("accion_sin_registro: %s %s: %s: %s", accion, detalle, type(e).__name__, e)
            raise ErrorCuenta(500, "accion_sin_registro", "La acción se hizo, pero el servidor no pudo anotar quién la "
                                                          "hizo. No la repitas; avisa a quien administra el servidor.") from e

    def listar(self) -> list[dict[str, Any]]:
        """Las últimas, la más nueva primero."""
        with self.base.leer() as con:
            filas = con.execute("SELECT a.*, c.correo, p.correo AS para_correo FROM acciones a "
                                "JOIN cuentas c ON c.id = a.cuenta LEFT JOIN cuentas p ON p.id = a.para "
                                "ORDER BY a.id DESC LIMIT ?", (ULTIMAS,)).fetchall()
        return [{"fecha": f["fecha"], "persona": f["correo"], "accion": f["accion"], "escenarioId": f["escenario"],
                 "version": f["version"], "carga": f["carga"], "periodo": f["periodo"], "guardadaId": f["guardada"],
                 "paraPersona": f["para_correo"]} for f in filas]
