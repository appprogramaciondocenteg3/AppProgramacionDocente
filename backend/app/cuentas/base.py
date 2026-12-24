"""``app.db``: lo propio de la aplicación (ARQUITECTURA A19). La consola de consultas nunca lo abre.

``sqlite3`` de la biblioteca estándar, con ``PRAGMA user_version`` para la versión del esquema. Una
conexión por operación. Otro proceso puede escribir a la vez (``python -m app.cuentas``): por eso
WAL, ``busy_timeout`` y ``BEGIN IMMEDIATE``, y no solo un candado.
"""

from __future__ import annotations

import os
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from app.carpetas import carpeta_de_datos

ARCHIVO = "app.db"
# Cada elemento lleva el esquema de la versión anterior a la suya. Los que ya están no se cambian.
_VERSIONES = (
    """
    CREATE TABLE cuentas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        correo TEXT NOT NULL UNIQUE,
        tipo TEXT NOT NULL CHECK (tipo IN ('administrador', 'lector')),
        activa INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1)),
        contrasena TEXT NOT NULL,
        debe_cambiar INTEGER NOT NULL CHECK (debe_cambiar IN (0, 1)),
        creada TEXT NOT NULL
    ) STRICT;
    CREATE TABLE sesiones (
        token TEXT PRIMARY KEY,
        cuenta INTEGER NOT NULL REFERENCES cuentas (id) ON DELETE CASCADE,
        vence REAL NOT NULL
    ) STRICT, WITHOUT ROWID;
    CREATE INDEX sesiones_por_cuenta ON sesiones (cuenta);
    """,
    # Lo gastado en la IA (Sesión BD5): una fila por mes, sin la pregunta ni quién la hizo.
    """
    CREATE TABLE gasto_ia (
        mes TEXT PRIMARY KEY,
        microdolares INTEGER NOT NULL,
        pedidos INTEGER NOT NULL
    ) STRICT, WITHOUT ROWID;
    """,
    # Quién archivó, borró o quitó algo (Sesión BD6): la cuenta y no el correo; las cuentas no se borran.
    """
    CREATE TABLE acciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,
        cuenta INTEGER NOT NULL REFERENCES cuentas (id),
        accion TEXT NOT NULL,
        escenario TEXT,
        version INTEGER,
        carga INTEGER,
        periodo TEXT
    ) STRICT;
    """,
    # Las consultas guardadas y quién da acceso a ellas (Sesión BD4). Sin borrado en cascada desde ``cuentas``:
    # si algún día se borra una cuenta, sus consultas no se pierden sin aviso.
    """
    CREATE TABLE cuenta_principal (
        uno INTEGER PRIMARY KEY CHECK (uno = 1),
        cuenta INTEGER NOT NULL REFERENCES cuentas (id)
    ) STRICT;
    CREATE TABLE guardadas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dueno INTEGER NOT NULL REFERENCES cuentas (id),
        nombre TEXT NOT NULL,
        sql TEXT NOT NULL,
        version INTEGER NOT NULL,
        creada TEXT NOT NULL,
        actualizada TEXT NOT NULL,
        actualizada_por INTEGER NOT NULL REFERENCES cuentas (id)
    ) STRICT;
    CREATE TABLE guardadas_accesos (
        guardada INTEGER NOT NULL REFERENCES guardadas (id) ON DELETE CASCADE,
        cuenta INTEGER NOT NULL REFERENCES cuentas (id),
        permiso TEXT NOT NULL CHECK (permiso IN ('ejecutar', 'editar')),
        PRIMARY KEY (guardada, cuenta)
    ) STRICT, WITHOUT ROWID;
    ALTER TABLE acciones ADD COLUMN guardada INTEGER;
    ALTER TABLE acciones ADD COLUMN para INTEGER REFERENCES cuentas (id);
    """,
)


class Base:
    def __init__(self, carpeta: str | Path) -> None:
        self.archivo = carpeta_de_datos(carpeta, "BD_RUTA", "las bases tienen cuentas y datos reales y") / ARCHIVO
        self._candado = threading.Lock()
        # Se crea ya con sus permisos: SQLite usa los mismos para los archivos -wal y -shm.
        os.close(os.open(self.archivo, os.O_CREAT | os.O_RDWR, 0o600))
        with closing(self._conectar()) as con:
            con.execute("PRAGMA journal_mode=WAL")
        with self.escribir() as con:
            version = con.execute("PRAGMA user_version").fetchone()[0]
            if version > len(_VERSIONES):
                raise ValueError(f"{ARCHIVO} es de una versión más nueva de la aplicación ({version}).")
            for numero, esquema in enumerate(_VERSIONES[version:], version + 1):
                for orden in filter(str.strip, esquema.split(";")):  # executescript confirmaría la transacción
                    con.execute(orden)
                con.execute(f"PRAGMA user_version={numero}")

    def _conectar(self) -> sqlite3.Connection:
        """``mode=rw``: si el archivo desaparece es un error, no una base nueva y vacía."""
        con = sqlite3.connect(f"{self.archivo.as_uri()}?mode=rw", uri=True, timeout=5, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        return con

    @contextmanager
    def leer(self) -> Iterator[sqlite3.Connection]:
        with closing(self._conectar()) as con:
            yield con

    @contextmanager
    def escribir(self) -> Iterator[sqlite3.Connection]:
        """Una transacción: se confirma al salir y, con cualquier error, no queda nada escrito."""
        with self._candado, closing(self._conectar()) as con:
            con.execute("BEGIN IMMEDIATE")
            try:
                yield con
            except BaseException:
                con.execute("ROLLBACK")
                raise
            con.execute("COMMIT")
