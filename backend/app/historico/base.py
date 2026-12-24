"""``datos.db``: el histórico por periodo, y lo único que abre la consola (A19).

Sigue a ``app/cuentas/base.py``, con dos diferencias: se prepara al primer uso y no al arrancar, para que
un ``datos.db`` dañado o de una versión más nueva no bote toda la aplicación, y revisa las claves foráneas
de toda la base antes de confirmar.
"""

from __future__ import annotations

import os
import sqlite3
import threading
from collections.abc import Iterator, Sequence
from contextlib import closing, contextmanager
from pathlib import Path

from app.carpetas import carpeta_de_datos
from app.historico.esquema import VERSIONES

ARCHIVO = "datos.db"


class Base:
    """Los errores de SQLite salen como ``sqlite3.Error``: nombran tablas y columnas, nunca valores."""

    def __init__(self, carpeta: str | Path, versiones: Sequence[str] = VERSIONES) -> None:
        self.archivo = carpeta_de_datos(carpeta, "BD_RUTA", "las bases tienen cuentas y datos reales y") / ARCHIVO
        self._versiones = versiones
        self._candado = threading.Lock()  # un solo escritor
        self._lista = False

    def _conectar(self, modo: str = "rw") -> sqlite3.Connection:
        """``mode=rw``: si el archivo desaparece es un error, no una base nueva y vacía."""
        con = sqlite3.connect(f"{self.archivo.as_uri()}?mode={modo}", uri=True, timeout=5, isolation_level=None,
                              check_same_thread=modo == "rw")  # a la consola la corta un reloj, desde otro hilo
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        if modo == "rw":
            con.execute("PRAGMA secure_delete=ON")  # lo que se quita no queda en el archivo: hay RUT (Sesión BD2)
        return con

    def _preparar(self) -> None:
        """Crea el archivo y lleva el esquema a la última versión, una vez. Con el candado tomado."""
        if self._lista:
            return
        try:
            # Se crea ya con sus permisos: SQLite usa los mismos para los archivos -wal y -shm.
            os.close(os.open(self.archivo, os.O_CREAT | os.O_RDWR, 0o600))
        except OSError as e:
            raise sqlite3.OperationalError(f"no se pudo crear {ARCHIVO}") from e
        with closing(self._conectar()) as con:
            con.execute("PRAGMA journal_mode=WAL")
            with _transaccion(con):
                version = con.execute("PRAGMA user_version").fetchone()[0]
                if version > len(self._versiones):
                    raise sqlite3.DatabaseError(f"{ARCHIVO} es de una versión más nueva de la aplicación ({version})")
                for numero, esquema in enumerate(self._versiones[version:], version + 1):
                    for orden in filter(str.strip, esquema.split(";")):  # executescript confirmaría la transacción
                        con.execute(orden)
                    con.execute(f"PRAGMA user_version={numero}")
        self._lista = True

    @contextmanager
    def leer(self) -> Iterator[sqlite3.Connection]:
        with self._candado:
            self._preparar()
        with closing(self._conectar()) as con:
            yield con

    @contextmanager
    def consultar(self) -> Iterator[sqlite3.Connection]:
        """Como ``leer``, con el archivo abierto en solo lectura: para la consola (Sesión BD3)."""
        with self._candado:
            self._preparar()
        with closing(self._conectar("ro")) as con:
            yield con

    @contextmanager
    def escribir(self) -> Iterator[sqlite3.Connection]:
        """Una transacción: se confirma al salir si las claves foráneas calzan y, con cualquier error, no
        queda nada escrito."""
        with self._candado:
            self._preparar()
            with closing(self._conectar()) as con, _transaccion(con):
                yield con


@contextmanager
def _transaccion(con: sqlite3.Connection) -> Iterator[None]:
    con.execute("BEGIN IMMEDIATE")
    try:
        yield
        mala = con.execute("PRAGMA foreign_key_check").fetchone()
        if mala is not None:
            raise sqlite3.IntegrityError(f"clave foránea sin destino: {mala[0]} → {mala[2]}")
        con.execute("COMMIT")
    except BaseException:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
