"""Aplicación FastAPI. Se inicia con ``uvicorn app.main:app --reload`` desde backend/."""

from fastapi import FastAPI

from app.contenedor import Contenedor
from app.http import errores, escenarios, salud


def crear_app(contenedor: Contenedor | None = None) -> FastAPI:
    aplicacion = FastAPI(title="Programación Docente PUCV — app de horarios", version="0.1.0")
    aplicacion.state.contenedor = contenedor or Contenedor.en_memoria()
    aplicacion.include_router(salud.router)
    aplicacion.include_router(escenarios.router)
    errores.registrar(aplicacion)
    return aplicacion


app = crear_app()
