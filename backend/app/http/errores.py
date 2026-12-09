"""Errores de los casos de uso → códigos HTTP, con un mensaje para mostrar en ``detalle``."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from motor.aplicacion.errores import ClaseNoEncontrada, ConflictoDeVersion, EscenarioNoEncontrado
from motor.dominio.cambios import MovimientoInvalido

_CODIGOS: list[tuple[type[Exception], int, str | None]] = [
    (EscenarioNoEncontrado, 404, "No encontré ese horario. Si el servidor se reinició, vuelve a importarlo."),
    (ClaseNoEncontrada, 404, None),
    (ConflictoDeVersion, 409, "El horario cambió desde que lo cargaste. Vuelve a cargarlo antes de aplicar."),
    (MovimientoInvalido, 422, None),
]


def registrar(aplicacion: FastAPI) -> None:
    for tipo, codigo, mensaje in _CODIGOS:
        def manejar(_: Request, error: Exception, codigo: int = codigo, mensaje: str | None = mensaje) -> JSONResponse:
            return JSONResponse({"detalle": mensaje or str(error)}, status_code=codigo)

        aplicacion.add_exception_handler(tipo, manejar)
