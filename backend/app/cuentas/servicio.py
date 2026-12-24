"""Las cuentas y sus sesiones, sobre ``app.db``. Sin HTTP: lo usan las rutas y ``python -m app.cuentas``."""

from __future__ import annotations

import hashlib
import re
import secrets
import sqlite3
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from app.cuentas import contrasenas
from app.cuentas.base import Base
from app.cuentas.intentos import Intentos
from app.cuentas.modelo import Cuenta, ErrorCuenta, Tipo

DURACION = 12 * 60 * 60  # segundos, desde que se entra [PROP]
_CORREO = re.compile(r"[^@\s\x00-\x1f\x7f]+@[^@\s\x00-\x1f\x7f]+\.[^@\s\x00-\x1f\x7f]+")


def normalizar_correo(correo: str) -> str:
    return correo.strip().lower()


def _huella(token: str) -> str:
    """Lo que se guarda del token: con una copia de la base no se puede usar una sesión."""
    return hashlib.sha256(token.encode("utf-8", "replace")).hexdigest()


def _cuenta(fila: sqlite3.Row) -> Cuenta:
    return Cuenta(id=fila["id"], correo=fila["correo"], tipo=fila["tipo"], activa=bool(fila["activa"]),
                  debe_cambiar=bool(fila["debe_cambiar"]), creada=fila["creada"])


def _fila(con: sqlite3.Connection, id_cuenta: int) -> sqlite3.Row:
    fila = con.execute("SELECT * FROM cuentas WHERE id = ?", (id_cuenta,)).fetchone()
    if fila is None:
        raise ErrorCuenta(404, "cuenta_no_encontrada", "No existe esa cuenta.")
    return fila


def _credenciales_invalidas() -> ErrorCuenta:
    return ErrorCuenta(401, "credenciales_invalidas", "El correo o la contraseña no son correctos.")


class Cuentas:
    def __init__(self, carpeta: str | Path, reloj: Callable[[], float] = time.time) -> None:
        self.base = Base(carpeta)
        self.reloj = reloj
        self.intentos = Intentos(lambda: self.reloj())

    # --- Sesiones ---

    def _abrir(self, con: sqlite3.Connection, id_cuenta: int) -> str:
        con.execute("DELETE FROM sesiones WHERE vence <= ?", (self.reloj(),))
        token = secrets.token_urlsafe(32)
        con.execute("INSERT INTO sesiones VALUES (?, ?, ?)", (_huella(token), id_cuenta, self.reloj() + DURACION))
        return token

    def _comprobar(self, correo: str, contrasena: str, origen: str) -> sqlite3.Row | None:
        """La fila de la cuenta si la contraseña es la suya y está activa. Cuenta el intento."""
        acierto = self.intentos.anotar(correo, origen)
        with self.base.leer() as con:
            fila = con.execute("SELECT * FROM cuentas WHERE correo = ?", (correo,)).fetchone()
        if not contrasenas.coincide(contrasena, fila["contrasena"] if fila else None) or not fila["activa"]:
            return None
        acierto()
        return fila

    def _sigue_igual(self, con: sqlite3.Connection, fila: sqlite3.Row) -> None:
        """La contraseña se comprobó fuera de la transacción: que nadie la cambiara ni desactivara la cuenta."""
        ahora = _fila(con, fila["id"])
        if not ahora["activa"] or ahora["contrasena"] != fila["contrasena"]:
            raise _credenciales_invalidas()

    def ingresar(self, correo: str, contrasena: str, origen: str) -> tuple[Cuenta, str]:
        """La cuenta y el token de su sesión nueva. El error no dice si falló el correo o la contraseña."""
        fila = self._comprobar(normalizar_correo(correo), contrasena, origen)
        if fila is None:
            raise _credenciales_invalidas()
        with self.base.escribir() as con:
            self._sigue_igual(con, fila)
            return _cuenta(_fila(con, fila["id"])), self._abrir(con, fila["id"])

    def de_token(self, token: str) -> Cuenta | None:
        """La cuenta de una sesión vigente. Se lee en cada pedido: un cambio de tipo rige de inmediato."""
        with self.base.leer() as con:
            fila = con.execute("SELECT c.* FROM sesiones s JOIN cuentas c ON c.id = s.cuenta "
                               "WHERE s.token = ? AND s.vence > ? AND c.activa = 1",
                               (_huella(token), self.reloj())).fetchone()
        return None if fila is None else _cuenta(fila)

    def salir(self, token: str) -> None:
        with self.base.escribir() as con:
            con.execute("DELETE FROM sesiones WHERE token = ?", (_huella(token),))

    def cambiar_propia(self, cuenta: Cuenta, actual: str, nueva: str, origen: str) -> tuple[Cuenta, str]:
        """Cierra todas las sesiones de la cuenta y abre una nueva para quien hizo el cambio."""
        contrasenas.exigir_valida(nueva)
        fila = self._comprobar(cuenta.correo, actual, origen)
        if fila is None:
            raise ErrorCuenta(422, "contrasena_actual_incorrecta", "La contraseña actual no es correcta.")
        if contrasenas.coincide(nueva, fila["contrasena"]):
            raise ErrorCuenta(422, "contrasena_igual", "La contraseña nueva tiene que ser distinta de la actual.")
        cifrada = contrasenas.cifrar(nueva)
        with self.base.escribir() as con:
            self._sigue_igual(con, fila)
            self._poner(con, cuenta.id, cifrada, debe_cambiar=False)
            return _cuenta(_fila(con, cuenta.id)), self._abrir(con, cuenta.id)

    # --- Cuentas ---

    def _poner(self, con: sqlite3.Connection, id_cuenta: int, cifrada: str, debe_cambiar: bool) -> None:
        con.execute("UPDATE cuentas SET contrasena = ?, debe_cambiar = ? WHERE id = ?",
                    (cifrada, int(debe_cambiar), id_cuenta))
        con.execute("DELETE FROM sesiones WHERE cuenta = ?", (id_cuenta,))

    def listar(self) -> list[Cuenta]:
        with self.base.leer() as con:
            return [_cuenta(f) for f in con.execute("SELECT * FROM cuentas ORDER BY correo")]

    def crear(self, correo: str, tipo: Tipo, contrasena: str, debe_cambiar: bool = True) -> Cuenta:
        correo = normalizar_correo(correo)
        if len(correo) > 254 or not _CORREO.fullmatch(correo):
            raise ErrorCuenta(422, "correo_invalido", "Escribe un correo válido.")
        contrasenas.exigir_valida(contrasena)
        cifrada = contrasenas.cifrar(contrasena)
        with self.base.escribir() as con:
            if con.execute("SELECT 1 FROM cuentas WHERE correo = ?", (correo,)).fetchone():
                raise ErrorCuenta(409, "correo_repetido", "Ya hay una cuenta con ese correo.")
            creada = datetime.fromtimestamp(self.reloj(), UTC).isoformat(timespec="seconds")
            nueva = con.execute("INSERT INTO cuentas (correo, tipo, contrasena, debe_cambiar, creada) "
                                "VALUES (?, ?, ?, ?, ?)", (correo, tipo, cifrada, int(debe_cambiar), creada))
            assert nueva.lastrowid is not None
            return _cuenta(_fila(con, nueva.lastrowid))

    def cambiar(self, id_cuenta: int, tipo: Tipo | None = None, activa: bool | None = None) -> Cuenta:
        """Cambia el tipo o si está activa. 409 si no quedaría ningún administrador activo."""
        with self.base.escribir() as con:
            fila = _fila(con, id_cuenta)
            tipo = fila["tipo"] if tipo is None else tipo
            activa = bool(fila["activa"]) if activa is None else activa
            con.execute("UPDATE cuentas SET tipo = ?, activa = ? WHERE id = ?", (tipo, int(activa), id_cuenta))
            if fila["tipo"] == "administrador" and fila["activa"] and not con.execute(
                    "SELECT 1 FROM cuentas WHERE tipo = 'administrador' AND activa = 1").fetchone():
                raise ErrorCuenta(409, "ultimo_administrador", "Es el último administrador activo: antes de "
                                  "quitarle el acceso, crea otro o cambia el tipo de otra cuenta.")
            if not activa:
                con.execute("DELETE FROM sesiones WHERE cuenta = ?", (id_cuenta,))
            return _cuenta(_fila(con, id_cuenta))

    def poner_contrasena(self, id_cuenta: int, contrasena: str) -> Cuenta:
        """La pone un administrador: cierra las sesiones de la cuenta y pide cambiarla al entrar."""
        contrasenas.exigir_valida(contrasena)
        cifrada = contrasenas.cifrar(contrasena)
        with self.base.escribir() as con:
            _fila(con, id_cuenta)
            self._poner(con, id_cuenta, cifrada, debe_cambiar=True)
            return _cuenta(_fila(con, id_cuenta))

    def designar_principal(self, correo: str) -> Cuenta:
        """Desde el servidor (``python -m app.cuentas principal``): quien ve todas las consultas guardadas y da acceso
        a ellas (Sesión BD4). Hay uno; reemplaza al anterior."""
        with self.base.escribir() as con:
            fila = con.execute("SELECT * FROM cuentas WHERE correo = ?", (normalizar_correo(correo),)).fetchone()
            if fila is None:
                raise ErrorCuenta(404, "cuenta_no_encontrada", "No existe esa cuenta.")
            if fila["tipo"] != "administrador" or not fila["activa"]:
                raise ErrorCuenta(422, "principal_no_valido", "La cuenta principal tiene que ser de administrador y "
                                                              "estar activa.")
            con.execute("INSERT OR REPLACE INTO cuenta_principal VALUES (1, ?)", (fila["id"],))
            return _cuenta(fila)

    def recuperar_administrador(self, correo: str, contrasena: str) -> Cuenta:
        """Desde el servidor (``python -m app.cuentas``): deja la cuenta como administrador activo."""
        contrasenas.exigir_valida(contrasena)
        cifrada = contrasenas.cifrar(contrasena)
        with self.base.escribir() as con:
            fila = con.execute("SELECT id FROM cuentas WHERE correo = ?", (normalizar_correo(correo),)).fetchone()
            if fila is None:
                raise ErrorCuenta(404, "cuenta_no_encontrada", "No existe esa cuenta.")
            con.execute("UPDATE cuentas SET tipo = 'administrador', activa = 1 WHERE id = ?", (fila["id"],))
            self._poner(con, fila["id"], cifrada, debe_cambiar=False)
            return _cuenta(_fila(con, fila["id"]))
