"""La cuenta y los errores del ingreso."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

Tipo = Literal["administrador", "lector"]
ROL = {"administrador": "Administrador", "lector": "Lector"}  # como se registra y se muestra


class ErrorCuenta(Exception):
    """Error con su estado HTTP, un código para la interfaz y un mensaje para el usuario."""

    def __init__(self, estado: int, codigo: str, mensaje: str, **extra: Any) -> None:
        super().__init__(mensaje)
        self.estado = estado
        self.cuerpo: dict[str, Any] = {"codigo": codigo, "mensaje": mensaje, **extra}

    @property
    def cabeceras(self) -> dict[str, str]:
        segundos = self.cuerpo.get("segundos")
        return {"cache-control": "no-store", **({} if segundos is None else {"retry-after": str(segundos)})}


@dataclass(frozen=True)
class Cuenta:
    """Sin la contraseña ni su hash: esos no salen de ``servicio``."""

    id: int
    correo: str
    tipo: Tipo
    activa: bool
    debe_cambiar: bool
    creada: str

    @property
    def es_administrador(self) -> bool:
        return self.tipo == "administrador"

    @property
    def rol(self) -> str:
        return ROL[self.tipo]


def sin_permiso() -> ErrorCuenta:
    return ErrorCuenta(403, "sin_permiso", "Tu cuenta es de lector: esto solo lo puede hacer un administrador.")
