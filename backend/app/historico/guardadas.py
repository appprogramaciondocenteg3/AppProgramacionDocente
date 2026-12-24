"""Las consultas guardadas (Sesión BD4, specs/consultas-guardadas/SPEC.md): de quién son, quién las ve y quién las cambia.

Van en ``app.db``, que la consola no abre (A19). Aquí no se corre nada: eso es de ``consola``. Ni el nombre ni el SQL
van a un registro o a un mensaje de error.
"""

from __future__ import annotations

import sqlite3
import unicodedata
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any, Literal

from app.cuentas.acciones import AccionGuardada, anotar_guardada
from app.cuentas.base import Base
from app.cuentas.modelo import Cuenta
from app.escenarios.modelo import ErrorEscenario
from app.historico.consola import LARGO_SQL
from app.rut import trae_rut

Permiso = Literal["ejecutar", "editar"]
LARGO_NOMBRE = 100  # [PROP]

# Las que ve la cuenta ``:yo``; ``:principal`` es 1 si es el administrador principal.
_LAS_QUE_VE = """
SELECT g.*, d.correo AS dueno_correo, d.activa AS dueno_activa, u.correo AS actualizada_por_correo, a.permiso
FROM guardadas g
JOIN cuentas d ON d.id = g.dueno
JOIN cuentas u ON u.id = g.actualizada_por
LEFT JOIN guardadas_accesos a ON a.guardada = g.id AND a.cuenta = :yo
WHERE (g.dueno = :yo OR a.permiso IS NOT NULL OR :principal)
"""


@dataclass(frozen=True)
class Puede:
    """Qué puede hacer con una consulta quien ya la ve. Verla es poder correrla."""

    editar: bool
    borrar: bool
    compartir: bool


_QUIEN_PUEDE = {
    "editar": "Tu acceso a esta consulta es solo para ejecutarla. La cambian su dueño, el administrador principal y "
              "quien tenga acceso para editar.",
    "borrar": "Esta consulta la borran solo su dueño o el administrador principal.",
    "compartir": "El acceso a una consulta lo da y lo quita solo el administrador principal.",
}


def _rechazo(codigo: str, mensaje: str) -> ErrorEscenario:
    return ErrorEscenario(422, codigo, mensaje)


def _ahora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _sin_rut(texto: str) -> None:
    if trae_rut(texto):
        raise _rechazo("guardada_con_rut", "No se guardó: el nombre o la consulta traen algo con forma de RUT, y un RUT "
                       "no se guarda ahí. Quítalo, o corre la consulta en la consola sin guardarla. Si es otro número, "
                       "evita 7 o más cifras seguidas y deja un espacio después de cada coma.")


def _nombre_valido(nombre: str) -> str:
    nombre = nombre.strip()
    tipos = [unicodedata.category(c) for c in nombre]
    # Al menos una letra, cifra o signo: uno hecho solo de espacios de ancho cero se vería vacío.
    if len(nombre) > LARGO_NOMBRE or not any(t[0] in "LNPS" for t in tipos) or {"Cc", "Cs", "Zl", "Zp"} & set(tipos):
        raise _rechazo("nombre_invalido", f"Escribe un nombre de una línea, de hasta {LARGO_NOMBRE} caracteres.")
    _sin_rut(nombre)
    return nombre


def _sql_valido(sql: str) -> str:
    """Tal como se escribió. Si corre o no, lo dice la consola cada vez."""
    if not sql.strip():
        raise _rechazo("sql_vacio", "Escribe una consulta.")
    if len(sql) > LARGO_SQL:
        raise _rechazo("sql_demasiado_largo", f"La consulta pasa de {LARGO_SQL} caracteres.")
    try:
        sql.encode()
    except UnicodeEncodeError:
        raise _rechazo("sql_invalido", "La consulta tiene un carácter que no es válido.") from None
    _sin_rut(sql)
    return sql


def _principal(con: sqlite3.Connection) -> sqlite3.Row | None:
    """El administrador principal; ``None`` también mientras esa cuenta esté desactivada o sea de lector."""
    fila: sqlite3.Row | None = con.execute("SELECT c.id, c.correo FROM cuenta_principal p JOIN cuentas c ON c.id = p.cuenta "
                                           "WHERE c.activa = 1 AND c.tipo = 'administrador'").fetchone()
    return fila


def _es_principal(con: sqlite3.Connection, cuenta: Cuenta) -> bool:
    principal = _principal(con)
    return principal is not None and principal["id"] == cuenta.id


def _puede(fila: sqlite3.Row, cuenta: Cuenta, es_principal: bool) -> Puede:
    """El único lugar que decide qué puede hacer cada uno (SPEC, sección 2)."""
    manda = es_principal or fila["dueno"] == cuenta.id
    return Puede(editar=manda or fila["permiso"] == "editar", borrar=manda, compartir=es_principal)


def _abierta(con: sqlite3.Connection, id_guardada: int, cuenta: Cuenta, para: str | None = None) -> sqlite3.Row:
    """La consulta, si la ve. 404 si no, igual que si no existe; 403 si la ve y no puede hacer ``para``."""
    es_principal = _es_principal(con, cuenta)
    fila: sqlite3.Row | None = con.execute(f"{_LAS_QUE_VE} AND g.id = :id", {
        "yo": cuenta.id, "principal": es_principal, "id": id_guardada}).fetchone()
    if fila is None:
        raise ErrorEscenario(404, "guardada_no_encontrada", "No existe esa consulta guardada, o no tienes acceso a ella.")
    if para is not None and not getattr(_puede(fila, cuenta, es_principal), para):
        raise ErrorEscenario(403, "guardada_sin_permiso", _QUIEN_PUEDE[para])
    return fila


def _exigir_version(fila: sqlite3.Row, version: int) -> None:
    if fila["version"] != version:
        raise ErrorEscenario(409, "version_desactualizada", "Alguien cambió esta consulta después de que la abriste. "
                                                            "Vuelve a abrirla antes de seguir.")


def _vista(con: sqlite3.Connection, fila: sqlite3.Row, cuenta: Cuenta, es_principal: bool) -> dict[str, Any]:
    """Sin el SQL: la lista no lo lleva."""
    puede = _puede(fila, cuenta, es_principal)
    accesos = None
    if puede.borrar:  # el dueño y el principal
        accesos = [{"cuenta": a["id"], "correo": a["correo"], "permiso": a["permiso"],
                    "vigente": bool(a["activa"]) and a["tipo"] == "administrador"}
                   for a in con.execute("SELECT c.*, a.permiso FROM guardadas_accesos a JOIN cuentas c ON c.id = a.cuenta "
                                        "WHERE a.guardada = ? ORDER BY c.correo", (fila["id"],))]
    return {"id": fila["id"], "nombre": fila["nombre"], "version": fila["version"],
            "dueno": {"id": fila["dueno"], "correo": fila["dueno_correo"], "activa": bool(fila["dueno_activa"])},
            "esMia": fila["dueno"] == cuenta.id, "puede": asdict(puede), "creada": fila["creada"],
            "actualizada": fila["actualizada"], "actualizadaPor": fila["actualizada_por_correo"], "accesos": accesos}


def _completa(con: sqlite3.Connection, id_guardada: int, cuenta: Cuenta) -> dict[str, Any]:
    fila = _abierta(con, id_guardada, cuenta)
    return {**_vista(con, fila, cuenta, _es_principal(con, cuenta)), "sql": fila["sql"]}


class Guardadas:
    def __init__(self, base: Base) -> None:
        self._base = base  # ``app.db``

    def listar(self, cuenta: Cuenta) -> dict[str, Any]:
        with self._base.leer() as con:
            principal = _principal(con)
            es_principal = _es_principal(con, cuenta)
            filas = con.execute(_LAS_QUE_VE, {"yo": cuenta.id, "principal": es_principal}).fetchall()
            filas.sort(key=lambda f: (f["nombre"].casefold(), f["id"]))
            return {"guardadas": [_vista(con, f, cuenta, es_principal) for f in filas],
                    "principal": None if principal is None else principal["correo"]}

    def abrir(self, cuenta: Cuenta, id_guardada: int) -> dict[str, Any]:
        with self._base.leer() as con:
            return _completa(con, id_guardada, cuenta)

    def para_correr(self, cuenta: Cuenta, id_guardada: int) -> tuple[str, int]:
        """El SQL y su versión."""
        with self._base.leer() as con:
            fila = _abierta(con, id_guardada, cuenta)
            return fila["sql"], fila["version"]

    def guardar(self, cuenta: Cuenta, nombre: str, sql: str) -> dict[str, Any]:
        nombre, sql, ahora = _nombre_valido(nombre), _sql_valido(sql), _ahora()
        with self._base.escribir() as con:
            nueva = con.execute("INSERT INTO guardadas (dueno, nombre, sql, version, creada, actualizada, actualizada_por) "
                                "VALUES (?, ?, ?, 1, ?, ?, ?)", (cuenta.id, nombre, sql, ahora, ahora, cuenta.id)).lastrowid
            assert nueva is not None
            return _completa(con, nueva, cuenta)

    def cambiar(self, cuenta: Cuenta, id_guardada: int, version: int, nombre: str | None,
                sql: str | None) -> dict[str, Any]:
        nombre = None if nombre is None else _nombre_valido(nombre)
        sql = None if sql is None else _sql_valido(sql)
        with self._base.escribir() as con:
            _exigir_version(_abierta(con, id_guardada, cuenta, "editar"), version)
            con.execute("UPDATE guardadas SET nombre = coalesce(?, nombre), sql = coalesce(?, sql), version = version + 1, "
                        "actualizada = ?, actualizada_por = ? WHERE id = ?", (nombre, sql, _ahora(), cuenta.id, id_guardada))
            return _completa(con, id_guardada, cuenta)

    def borrar(self, cuenta: Cuenta, id_guardada: int, version: int) -> None:
        with self._base.escribir() as con:
            _exigir_version(_abierta(con, id_guardada, cuenta, "borrar"), version)
            con.execute("DELETE FROM guardadas WHERE id = ?", (id_guardada,))
            anotar_guardada(con, cuenta, "borrar_guardada", id_guardada)

    def dar_acceso(self, cuenta: Cuenta, id_guardada: int, para: int, permiso: Permiso) -> dict[str, Any]:
        with self._base.escribir() as con:
            fila = _abierta(con, id_guardada, cuenta, "compartir")
            otra = con.execute("SELECT * FROM cuentas WHERE id = ?", (para,)).fetchone()
            if otra is None:
                raise ErrorEscenario(404, "cuenta_no_encontrada", "No existe esa cuenta.")
            if not otra["activa"]:
                raise _rechazo("cuenta_inactiva", "Esa cuenta está desactivada: no puede entrar.")
            if otra["tipo"] != "administrador":
                raise _rechazo("cuenta_de_lector", "Esa cuenta es de lector. Una consulta muestra el histórico, que tiene "
                                                   "el RUT de los alumnos: solo se comparte con un administrador.")
            if para in (fila["dueno"], cuenta.id):  # el dueño o el principal; va al final porque uno que ya no administra no la ve
                raise _rechazo("acceso_innecesario", "Esa cuenta ya puede ver y cambiar esta consulta.")
            antes = con.execute("SELECT permiso FROM guardadas_accesos WHERE guardada = ? AND cuenta = ?",
                                (id_guardada, para)).fetchone()
            if antes is None or antes["permiso"] != permiso:
                con.execute("INSERT OR REPLACE INTO guardadas_accesos VALUES (?, ?, ?)", (id_guardada, para, permiso))
                accion: AccionGuardada = "compartir_editar" if permiso == "editar" else "compartir_ejecutar"
                anotar_guardada(con, cuenta, accion, id_guardada, para)
            return _completa(con, id_guardada, cuenta)

    def quitar_acceso(self, cuenta: Cuenta, id_guardada: int, para: int) -> dict[str, Any]:
        with self._base.escribir() as con:
            _abierta(con, id_guardada, cuenta, "compartir")
            if not con.execute("DELETE FROM guardadas_accesos WHERE guardada = ? AND cuenta = ?",
                               (id_guardada, para)).rowcount:
                raise ErrorEscenario(404, "acceso_no_encontrado", "Esa cuenta no tiene acceso a esta consulta.")
            anotar_guardada(con, cuenta, "quitar_acceso", id_guardada, para)
            return _completa(con, id_guardada, cuenta)
