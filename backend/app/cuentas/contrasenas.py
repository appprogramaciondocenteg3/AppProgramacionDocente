"""El hash de las contraseñas: ``scrypt`` con sal. Nunca se guarda, muestra ni registra la contraseña."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import unicodedata
from functools import lru_cache

from app.cuentas.modelo import ErrorCuenta

MINIMO, MAXIMO = 10, 200  # caracteres [PROP]
COSTO = (2**14, 8, 1)  # N, r, p: unos 16 MB y 50 ms


def _normal(contrasena: str) -> bytes:
    """NFC: una «ñ» escrita en Mac y en Windows es la misma."""
    return unicodedata.normalize("NFC", contrasena).encode("utf-8")


def _scrypt(contrasena: str, sal: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(_normal(contrasena), salt=sal, n=n, r=r, p=p, maxmem=256 * n * r * p, dklen=32)


def exigir_valida(contrasena: str) -> None:
    if not MINIMO <= len(contrasena) <= MAXIMO:
        raise ErrorCuenta(422, "contrasena_invalida", f"La contraseña debe tener entre {MINIMO} y {MAXIMO} caracteres.")


def cifrar(contrasena: str) -> str:
    """``scrypt$N$r$p$sal$hash``: con su costo, para poder subirlo sin invalidar las que ya están."""
    n, r, p = COSTO
    sal = secrets.token_bytes(16)
    return f"scrypt${n}${r}${p}${sal.hex()}${_scrypt(contrasena, sal, n, r, p).hex()}"


@lru_cache(maxsize=1)
def _senuelo(costo: tuple[int, int, int]) -> str:
    return cifrar(secrets.token_hex(16))


def coincide(contrasena: str, guardado: str | None) -> bool:
    """Sin ``guardado`` (un correo que no existe) calcula igual un hash: la demora no delata qué correos hay."""
    _, n, r, p, sal, esperado = (guardado or _senuelo(COSTO)).split("$")
    igual = hmac.compare_digest(_scrypt(contrasena, bytes.fromhex(sal), int(n), int(r), int(p)), bytes.fromhex(esperado))
    return igual and guardado is not None
