"""El único lugar donde se comprueba la sesión: un middleware que corre antes de leer el cuerpo.

Deja la cuenta en el pedido; una ruta la lee con ``cuenta_de``.
"""

from __future__ import annotations

import logging
import sqlite3

from fastapi.concurrency import run_in_threadpool
from starlette.requests import HTTPConnection
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.cuentas.modelo import Cuenta, ErrorCuenta, sin_permiso
from app.cuentas.permisos import nivel
from app.cuentas.servicio import Cuentas

COOKIE = "pd_sesion"
_CLAVE = "pd.cuenta"
_registro = logging.getLogger(__name__)


def cuenta_de(pedido: HTTPConnection) -> Cuenta | None:
    """Quién hace el pedido; ``None`` en una ruta pública o sin la guardia."""
    return pedido.scope.get(_CLAVE)


def cuenta_actual(pedido: HTTPConnection) -> Cuenta:
    """Como ``cuenta_de``, para una ruta que necesita saber quién es."""
    cuenta = cuenta_de(pedido)
    if cuenta is None:  # la guardia ya lo negó; por si alguien monta las rutas sin ella
        raise ErrorCuenta(401, "sin_sesion", "Tu sesión no está iniciada o ya venció: vuelve a entrar.")
    return cuenta


def ve_personas(pedido: HTTPConnection) -> bool:
    """Solo un administrador ve quién hizo cada cosa (V-15): el lector recibe el rol."""
    cuenta = cuenta_de(pedido)
    return cuenta is not None and cuenta.es_administrador


def responder(error: ErrorCuenta) -> JSONResponse:
    return JSONResponse(status_code=error.estado, content=error.cuerpo, headers=error.cabeceras)


def base_ilegible(error: sqlite3.Error) -> ErrorCuenta:
    """Queda en el registro sin datos: los mensajes de SQLite nombran tablas y columnas, no valores."""
    _registro.error("cuentas_ilegibles: %s: %s", type(error).__name__, error)
    return ErrorCuenta(500, "cuentas_ilegibles", "El servidor no pudo leer o guardar las cuentas.")


def _ruta(scope: Scope) -> str:
    """La ruta sin el prefijo donde está montada la API (``/api`` en ``app.sitio``)."""
    ruta, raiz = scope["path"], scope.get("root_path", "")
    return ruta[len(raiz):] if raiz and ruta.startswith(f"{raiz}/") else ruta


class Guardia:
    def __init__(self, app: ASGIApp, cuentas: Cuentas | None) -> None:
        self.app = app
        self.cuentas = cuentas

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            try:
                scope[_CLAVE] = await self._autorizar(scope)
            except sqlite3.Error as error:
                await responder(base_ilegible(error))(scope, receive, send)
                return
            except ErrorCuenta as error:
                await responder(error)(scope, receive, send)
                return
        await self.app(scope, receive, send)

    async def _autorizar(self, scope: Scope) -> Cuenta | None:
        metodo, ruta = scope["method"], _ruta(scope)
        if ruta == "/salud" and metodo in ("GET", "HEAD"):
            return None
        if self.cuentas is None:
            raise ErrorCuenta(503, "sin_base", "El servidor no tiene dónde guardar las cuentas: "
                                               "falta configurar BD_RUTA.")
        pedido = HTTPConnection(scope)
        # Además de SameSite: los navegadores dicen desde dónde sale el pedido y una página no lo puede cambiar.
        if metodo not in ("GET", "HEAD") and pedido.headers.get("sec-fetch-site", "none") not in ("same-origin", "none"):
            raise ErrorCuenta(403, "origen_no_permitido", "Este pedido no salió de la aplicación.")
        exigido = nivel(metodo, ruta)
        if exigido == "publico":
            return None
        token = pedido.cookies.get(COOKIE)
        cuenta = await run_in_threadpool(self.cuentas.de_token, token) if token else None
        if cuenta is None:
            raise ErrorCuenta(401, "sin_sesion", "Tu sesión no está iniciada o ya venció: vuelve a entrar.")
        if exigido != "sesion" and cuenta.debe_cambiar:
            raise ErrorCuenta(403, "debe_cambiar_contrasena", "Antes de seguir, cambia la contraseña que te dieron.")
        if exigido == "administrador" and not cuenta.es_administrador:
            raise sin_permiso()
        return cuenta
