"""La consola: una consulta SQL de un administrador sobre ``datos.db``, y nada más que leer.

La seguridad es que en ``datos.db`` no haya nada que un administrador no pueda ver entero (A19); lo de aquí
impide escribir, salir de ese archivo y ocupar el servidor. Ni el SQL ni las filas van a un registro: pueden
traer un RUT (V-26). specs/historico-consola/SPEC.md.
"""

from __future__ import annotations

import math
import sqlite3
import threading
import time
from typing import Any

from app.escenarios.modelo import ErrorEscenario
from app.historico.base import Base
from app.historico.descripcion import VISTAS
from app.historico.servicio import legible

# Topes [PROP]: specs/historico-consola/SPEC.md, sección 2.
SEGUNDOS = 10.0
FILAS = 5000
TOTAL = 5_000_000  # caracteres de la respuesta, aproximados
CELDA = 100_000  # bytes
COLUMNAS = 100
LARGO_SQL = 20_000
A_LA_VEZ = 3

_PATRON_LIKE = 1000  # un patrón largo con muchos «%» sobre un texto largo no lo corta el tope de tiempo
_ENTERO_EXACTO = 2**53 - 1  # el mayor que un navegador lee sin redondear

ACCIONES = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE}
TABLAS = {*VISTAS, *(f"t_{vista}" for vista in VISTAS)}
FUNCIONES = set("""
count sum total avg min max group_concat string_agg median percentile percentile_cont percentile_disc
row_number rank dense_rank percent_rank cume_dist ntile lag lead first_value last_value nth_value
coalesce ifnull nullif iif if typeof
length lower upper substr substring trim ltrim rtrim replace instr like glob printf format concat concat_ws
char unicode hex quote
abs round sign ceil ceiling floor trunc mod sqrt pow power exp ln log log10 log2
date time datetime julianday strftime unixepoch timediff current_date current_time current_timestamp
""".split())

# Fallas de la base y no de la consulta: son el 500 de siempre.
_DE_LA_BASE = {sqlite3.SQLITE_BUSY, sqlite3.SQLITE_CANTOPEN, sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_IOERR,
               sqlite3.SQLITE_LOCKED, sqlite3.SQLITE_NOTADB, sqlite3.SQLITE_PERM,
               sqlite3.SQLITE_PROTOCOL, sqlite3.SQLITE_READONLY}
# Los errores que pone Python y no SQLite: cómo empieza cada uno y qué decir.
_DE_PYTHON = (("You can only execute one statement", "Escribe una sola consulta a la vez."),
              ("Incorrect number of bindings", "La consola no acepta parámetros: escribe el valor en lugar de «?» o «:nombre»."),
              ("the query contains a null character", "La consulta tiene un carácter nulo."))


def _rechazo(codigo: str, mensaje: str) -> ErrorEscenario:
    return ErrorEscenario(422, codigo, mensaje)


class _Vigilante:
    """Lo que SQLite pregunta mientras prepara y corre una consulta. Recuerda por qué la detuvo."""

    def __init__(self) -> None:
        self._fin = time.monotonic() + SEGUNDOS
        self.vencio = False
        self.negado: str | None = None

    def tarde(self) -> bool:
        self.vencio = self.vencio or time.monotonic() > self._fin
        return self.vencio

    def autorizar(self, accion: int, uno: str | None, dos: str | None, _base: str | None, _origen: str | None) -> int:
        """Lista blanca. ``_origen`` no se mira: un CTE con el nombre de una vista la suplanta (A19)."""
        if self.tarde():  # preparar también puede tardar, y ahí las versiones antiguas no avisan de otro modo
            return sqlite3.SQLITE_DENY
        if accion == sqlite3.SQLITE_READ:
            # Sin columna, ``uno`` puede ser un CTE: ``count(*)`` no lee ningún valor y llega con su nombre.
            contar = not dos and not (uno or "").lower().startswith("sqlite_")
            permitido, que = uno in TABLAS or contar, f"no se puede leer «{uno}»"
        elif accion == sqlite3.SQLITE_FUNCTION:
            permitido, que = (dos or "").lower() in FUNCIONES, f"la función «{dos}» no está permitida"
        else:
            permitido, que = accion in ACCIONES, "solo se puede consultar, con SELECT"
        if permitido:
            return sqlite3.SQLITE_OK
        self.negado = self.negado or que
        return sqlite3.SQLITE_DENY

    def error(self, e: sqlite3.Error) -> ErrorEscenario:
        """Qué decirle a la persona. ``e`` solo pasa al registro si es una falla de la base."""
        codigo = getattr(e, "sqlite_errorcode", None)
        if self.vencio:
            return _rechazo("tiempo_agotado", f"La consulta tardó más de {SEGUNDOS:g} segundos y se detuvo. Agrega un "
                                              "filtro, como el periodo, o revisa cómo se unen las tablas.")
        if self.negado is not None:
            return _rechazo("sql_no_permitido", f"La consola solo lee el histórico: {self.negado}.")
        if codigo == sqlite3.SQLITE_TOOBIG:
            return _rechazo("resultado_demasiado_grande", f"Un valor del resultado pasa de {CELDA // 1000} KB.")
        if codigo == sqlite3.SQLITE_FULL:  # la conexión no escribe: solo puede ser el disco temporal de un orden
            return _rechazo("resultado_demasiado_grande", "La consulta necesita más espacio del que hay en el servidor.")
        if codigo is not None and codigo & 0xFF in _DE_LA_BASE:
            raise e
        texto = str(e)
        propio = next((mensaje for inicio, mensaje in _DE_PYTHON if texto.startswith(inicio)), None)
        return _rechazo("sql_invalido", propio or f"SQLite no pudo correr la consulta: {texto}.")


def _asegurar(con: sqlite3.Connection, vigilante: _Vigilante) -> None:
    con.row_factory = None
    con.text_factory = lambda contenido: contenido.decode("utf-8", "replace")
    con.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)  # ni ``mode=ro`` ni ``query_only`` impiden ATTACH
    con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, CELDA)
    con.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, COLUMNAS)
    con.setlimit(sqlite3.SQLITE_LIMIT_LIKE_PATTERN_LENGTH, _PATRON_LIKE)
    con.set_progress_handler(vigilante.tarde, 1000)
    con.set_authorizer(vigilante.autorizar)


def _visible(valor: Any) -> Any:
    """El valor como cabe en JSON y como lo lee un navegador."""
    if isinstance(valor, bytes):
        return f"x'{valor.hex()}'"
    if isinstance(valor, float) and math.isinf(valor):
        return "Inf" if valor > 0 else "-Inf"
    if isinstance(valor, int) and abs(valor) > _ENTERO_EXACTO:
        return str(valor)
    return valor


def _leer(cursor: sqlite3.Cursor, vigilante: _Vigilante) -> tuple[list[list[Any]], bool]:
    """Las filas que caben en los topes, y si quedaron más."""
    filas: list[list[Any]] = []
    total = 0
    for cruda in cursor:
        if vigilante.tarde():
            raise sqlite3.OperationalError("interrupted")
        if len(filas) == FILAS:
            return filas, True
        fila = [_visible(v) for v in cruda]
        total += sum(len(v) if isinstance(v, str) else 8 for v in fila)
        if total > TOTAL:
            if not filas:
                raise _rechazo("resultado_demasiado_grande", "La primera fila del resultado ya es demasiado grande.")
            return filas, True
        filas.append(fila)
    return filas, False


class Consola:
    def __init__(self, base: Base) -> None:
        self._base = base
        self._turnos = threading.BoundedSemaphore(A_LA_VEZ)  # las consultas largas no ocupan todos los hilos

    def correr(self, sql: str) -> dict[str, Any]:
        if len(sql) > LARGO_SQL:
            raise _rechazo("sql_demasiado_largo", f"La consulta pasa de {LARGO_SQL} caracteres.")
        try:
            sql.encode()
        except UnicodeEncodeError:  # medio carácter de UTF-16, que JSON sí deja escribir
            raise _rechazo("sql_invalido", "La consulta tiene un carácter que no es válido.") from None
        if not self._turnos.acquire(blocking=False):
            raise ErrorEscenario(409, "consola_ocupada", "Hay otras consultas corriendo. Espera unos segundos y "
                                                         "vuelve a intentarlo.")
        try:
            with legible(), self._base.consultar() as con:
                return self._correr(con, sql)
        finally:
            self._turnos.release()

    @staticmethod
    def _correr(con: sqlite3.Connection, sql: str) -> dict[str, Any]:
        vigilante = _Vigilante()
        _asegurar(con, vigilante)
        try:
            cursor = con.execute(sql)
            if cursor.description is None:
                raise _rechazo("sql_vacio", "Escribe una consulta.")
            filas, hay_mas = _leer(cursor, vigilante)
        except sqlite3.Error as e:
            raise vigilante.error(e) from None
        return {"columnas": [c[0] for c in cursor.description], "filas": filas, "hayMas": hay_mas}


def esquema() -> dict[str, Any]:
    """Qué se puede consultar, sin abrir la base y sin un solo dato: también va a la IA (BD5)."""
    return {"vistas": [
        {"nombre": nombre, "queEs": vista.que_es,
         "columnas": [{"nombre": n, "queEs": c.que_es, "unidad": c.unidad} for n, c in vista.columnas.items()]}
        for nombre, vista in VISTAS.items()]}
