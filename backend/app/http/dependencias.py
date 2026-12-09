"""Acceso al contenedor desde los routers (inyección de dependencias de FastAPI)."""

from typing import cast

from fastapi import Request

from app.contenedor import Contenedor


def obtener_contenedor(request: Request) -> Contenedor:
    return cast(Contenedor, request.app.state.contenedor)
