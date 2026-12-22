"""Rutas ``/sesion`` y ``/cuentas``: HTTP ⇄ ``servicio``. specs/ingreso/SPEC.md.

Los permisos los comprueba ``guardia`` antes de llegar aquí.
"""

from __future__ import annotations

import sqlite3
from ipaddress import IPv6Address, ip_address
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, Path, Request
from fastapi.responses import JSONResponse, Response
from pydantic import Field, StrictBool, model_validator

from app.cuentas.guardia import COOKIE, Guardia, base_ilegible, cuenta_de, responder
from app.cuentas.modelo import Cuenta, ErrorCuenta, Tipo
from app.cuentas.servicio import DURACION, Cuentas
from app.escenarios.rutas_consultas import Pedido, Texto

_Texto = Annotated[Texto, Field(max_length=1000)]  # el largo de verdad lo revisa ``servicio``, con su mensaje
_Id = Annotated[int, Path(ge=1, le=2**53)]


class Ingreso(Pedido):
    correo: _Texto
    contrasena: _Texto


class CambioPropio(Pedido):
    contrasenaActual: _Texto  # noqa: N815 — nombres de la API
    contrasenaNueva: _Texto  # noqa: N815


class CuentaNueva(Pedido):
    correo: _Texto
    tipo: Tipo
    contrasena: _Texto


class CambioCuenta(Pedido):
    tipo: Tipo | None = None
    activa: StrictBool | None = None

    @model_validator(mode="after")
    def _alguno(self) -> CambioCuenta:
        if self.tipo is None and self.activa is None:
            raise ValueError("Indica tipo o activa.")
        return self


class ContrasenaNueva(Pedido):
    contrasena: _Texto


def vista_cuenta(c: Cuenta) -> dict[str, Any]:
    return {"id": c.id, "correo": c.correo, "tipo": c.tipo, "activa": c.activa,
            "debeCambiarContrasena": c.debe_cambiar, "creada": c.creada}


def vista_sesion(c: Cuenta) -> dict[str, Any]:
    """Quién entró y qué se le ofrece. La interfaz solo muestra u oculta: la que niega es la API."""
    return {"correo": c.correo, "tipo": c.tipo, "debeCambiarContrasena": c.debe_cambiar,
            "permisos": dict.fromkeys(("editar", "administrarCuentas", "usarConsultas"), c.es_administrador)}


def _json(contenido: Any, estado: int = 200) -> JSONResponse:
    return JSONResponse(contenido, status_code=estado, headers={"cache-control": "no-store"})


def _con_cookie(cuenta: Cuenta, token: str) -> JSONResponse:
    r = _json(vista_sesion(cuenta))
    r.set_cookie(COOKIE, token, max_age=DURACION, path="/", httponly=True, secure=True, samesite="strict")
    return r


def _origen(pedido: Request) -> str:
    """Todos llegan por el túnel, desde 127.0.0.1: la dirección de cada uno la pone Cloudflare. De una IPv6
    cuenta solo su red /64: quien tiene una puede usar todas sus direcciones y pasaría el tope."""
    texto = (pedido.headers.get("cf-connecting-ip") or (pedido.client.host if pedido.client else ""))[:64]
    try:
        ip = ip_address(texto)
    except ValueError:
        return texto
    if ip.version == 4:
        return str(ip)
    return str(ip.ipv4_mapped or f"{IPv6Address(int(ip) >> 64 << 64)}/64")


def instalar_cuentas(app: FastAPI, cuentas: Cuentas | None) -> None:
    """Agrega las rutas y pone la guardia delante de **toda** la aplicación. Sin ``cuentas`` (falta
    ``BD_RUTA``) la guardia responde 503 a todo, salvo ``/salud``."""
    app.state.cuentas = cuentas  # para las pruebas
    app.add_middleware(Guardia, cuentas=cuentas)

    @app.exception_handler(ErrorCuenta)
    async def _error(_: Request, error: ErrorCuenta) -> JSONResponse:
        return responder(error)

    @app.exception_handler(sqlite3.Error)
    async def _error_base(_: Request, error: sqlite3.Error) -> JSONResponse:
        return responder(base_ilegible(error))

    if cuentas is None:
        return
    rutas = APIRouter()

    @rutas.post("/sesion")
    def entrar(p: Ingreso, pedido: Request) -> Response:
        nueva = cuentas.ingresar(p.correo, p.contrasena, _origen(pedido))
        if anterior := pedido.cookies.get(COOKIE):
            cuentas.salir(anterior)
        return _con_cookie(*nueva)

    @rutas.get("/sesion")
    def quien(pedido: Request) -> Response:
        return _json(vista_sesion(_actual(pedido)))

    @rutas.delete("/sesion", status_code=204)
    def salir(pedido: Request) -> Response:
        if token := pedido.cookies.get(COOKIE):
            cuentas.salir(token)
        r = Response(status_code=204, headers={"cache-control": "no-store"})
        r.delete_cookie(COOKIE, path="/", httponly=True, secure=True, samesite="strict")
        return r

    @rutas.put("/sesion/contrasena")
    def cambiar_la_mia(p: CambioPropio, pedido: Request) -> Response:
        return _con_cookie(*cuentas.cambiar_propia(_actual(pedido), p.contrasenaActual, p.contrasenaNueva,
                                                   _origen(pedido)))

    @rutas.get("/cuentas")
    def listar() -> Response:
        return _json({"cuentas": [vista_cuenta(c) for c in cuentas.listar()]})

    @rutas.post("/cuentas", status_code=201)
    def crear(p: CuentaNueva) -> Response:
        return _json(vista_cuenta(cuentas.crear(p.correo, p.tipo, p.contrasena)), 201)

    @rutas.patch("/cuentas/{id_cuenta}")
    def cambiar(id_cuenta: _Id, p: CambioCuenta) -> Response:
        return _json(vista_cuenta(cuentas.cambiar(id_cuenta, p.tipo, p.activa)))

    @rutas.put("/cuentas/{id_cuenta}/contrasena")
    def poner_contrasena(id_cuenta: _Id, p: ContrasenaNueva) -> Response:
        return _json(vista_cuenta(cuentas.poner_contrasena(id_cuenta, p.contrasena)))

    app.include_router(rutas)


def _actual(pedido: Request) -> Cuenta:
    cuenta = cuenta_de(pedido)
    if cuenta is None:  # la guardia ya lo negó; por si alguien monta las rutas sin ella
        raise ErrorCuenta(401, "sin_sesion", "Tu sesión no está iniciada o ya venció: vuelve a entrar.")
    return cuenta
