"""El sitio completo en un solo proceso: la interfaz de Angular en ``/`` y la API en ``/api``
(Sesión Despliegue, specs/despliegue/SPEC.md; D5: todo en el mismo servidor).

    INTERFAZ_DIR=../frontend/dist/frontend/browser ESCENARIOS_DIR=~/escenarios-pd \\
        BD_RUTA=~/bases-pd uvicorn app.sitio:sitio --host 127.0.0.1 --port 8080

La API es la misma de ``app.main`` (sus rutas no cambian: ``/api/salud`` llega como ``/salud``,
igual que con el proxy de ``ng serve``). Las rutas de Angular que no son archivos devuelven
``index.html``. Un tope de cuerpo corta las subidas grandes antes de que Starlette las guarde
enteras (revisión de la 13a, H4). Un solo proceso: sin ``--workers`` (specs/escenario).
"""

import os
from collections.abc import Mapping
from pathlib import Path

from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.main import LIMITE_BYTES, crear_app

# Un poco más que el tope de /importar (15 MB): el formulario multipart agrega sus encabezados.
TOPE_CUERPO = LIMITE_BYTES + 1024 * 1024


class InterfazSPA(StaticFiles):
    """Archivos de la interfaz; una ruta sin extensión que no existe es una ruta de Angular y
    recibe ``index.html``. ``index.html`` nunca queda en caché, para que una actualización se vea al
    recargar (los demás archivos llevan un hash en el nombre)."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            respuesta = await super().get_response(path, scope)
        except HTTPException as error:
            if error.status_code != 404 or "." in Path(path).name:
                raise
            respuesta = await super().get_response("index.html", scope)
        if respuesta.status_code == 404 and "." not in Path(path).name:
            respuesta = await super().get_response("index.html", scope)
        if getattr(respuesta, "path", "").endswith("index.html") or path in ("", ".", "index.html"):
            respuesta.headers["cache-control"] = "no-cache"
        return respuesta


class TopeCuerpo:
    """413 si ``Content-Length`` pasa del tope; si el cuerpo llega sin largo y lo pasa, la
    aplicación recibe una desconexión y deja de leer."""

    def __init__(self, app: ASGIApp, tope: int = TOPE_CUERPO) -> None:
        self.app = app
        self.tope = tope

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        largo = dict(scope["headers"]).get(b"content-length")
        if largo is not None and (not largo.isdigit() or int(largo) > self.tope):
            respuesta = JSONResponse({"detail": "El cuerpo del pedido es demasiado grande."}, status_code=413)
            await respuesta(scope, receive, send)
            return
        leidos = 0

        async def recibir() -> Message:
            nonlocal leidos
            mensaje = await receive()
            if mensaje["type"] == "http.request":
                leidos += len(mensaje.get("body", b""))
                if leidos > self.tope:
                    return {"type": "http.disconnect"}
            return mensaje

        await self.app(scope, recibir, send)


def crear_sitio(carpeta_interfaz: str | Path | None, carpeta_escenarios: str | Path | None = None,
                tope: int = TOPE_CUERPO, carpeta_bd: str | Path | None = None,
                entorno_ia: Mapping[str, str] | None = None) -> ASGIApp:
    """El sitio: la API de ``crear_app(carpeta_escenarios, carpeta_bd)`` en ``/api`` y la interfaz compilada de
    ``carpeta_interfaz`` en ``/``. ``ValueError`` si la carpeta de la interfaz no tiene
    ``index.html`` (falta ``npm run build``)."""
    if not carpeta_interfaz or not (Path(carpeta_interfaz) / "index.html").is_file():
        raise ValueError("INTERFAZ_DIR debe ser la carpeta compilada de la interfaz, con index.html "
                         "(frontend/dist/frontend/browser después de `npm run build`).")
    api = crear_app(carpeta_escenarios, carpeta_bd, entorno_ia)
    sitio = Starlette(routes=[Mount("/api", app=api),
                              Mount("/", app=InterfazSPA(directory=str(carpeta_interfaz), html=True))])
    return TopeCuerpo(sitio, tope)


sitio = crear_sitio(os.environ.get("INTERFAZ_DIR"), os.environ.get("ESCENARIOS_DIR"),
                    carpeta_bd=os.environ.get("BD_RUTA"), entorno_ia=os.environ) \
    if os.environ.get("INTERFAZ_DIR") else None
"""Para ``uvicorn app.sitio:sitio``. Sin ``INTERFAZ_DIR`` queda en ``None`` (las pruebas usan
``crear_sitio``), y uvicorn se niega a arrancar."""
