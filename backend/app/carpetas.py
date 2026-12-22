"""Las carpetas con datos (``ESCENARIOS_DIR``, ``BD_RUTA``): siempre fuera del repositorio."""

from __future__ import annotations

from pathlib import Path

REPOSITORIO = Path(__file__).resolve().parents[2]


def carpeta_de_datos(carpeta: str | Path, variable: str, contenido: str) -> Path:
    """La ruta completa de ``carpeta``, creada si falta y solo para el usuario del servidor.
    ``ValueError`` si está dentro del repositorio; se rechaza antes de crearla."""
    ruta = Path(carpeta).expanduser().resolve()
    if ruta.is_relative_to(REPOSITORIO):
        raise ValueError(f"{variable} ({ruta}) está dentro del repositorio: {contenido} "
                         "nunca se suben. Usa una carpeta fuera de él.")
    ruta.mkdir(parents=True, exist_ok=True, mode=0o700)
    return ruta
