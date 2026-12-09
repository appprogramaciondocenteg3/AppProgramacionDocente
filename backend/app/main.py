"""Punto de entrada de la API. Por ahora solo /salud."""

from fastapi import FastAPI

app = FastAPI(title="Programación Docente PUCV")


@app.get("/salud")
def salud() -> dict[str, str]:
    """Responde si el servidor está en pie."""
    return {"estado": "ok"}
