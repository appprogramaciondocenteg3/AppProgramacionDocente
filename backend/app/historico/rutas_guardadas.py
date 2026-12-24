"""Rutas de ``/historico/guardadas``: HTTP ⇄ ``guardadas`` y ``consola``. Solo para administradores: no están en
``cuentas/permisos.py``. specs/consultas-guardadas/SPEC.md."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Path, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, StrictInt, StrictStr, model_validator

from app.cuentas.guardia import cuenta_actual
from app.escenarios.modelo import ErrorEscenario
from app.historico.consola import Consola
from app.historico.guardadas import Guardadas, Permiso

_Id = Annotated[int, Path(ge=1, le=2**53)]


class _Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PedidoGuardar(_Pedido):
    nombre: StrictStr
    sql: StrictStr


class PedidoCambiar(_Pedido):
    version: StrictInt
    nombre: StrictStr | None = None
    sql: StrictStr | None = None

    @model_validator(mode="after")
    def _alguno(self) -> PedidoCambiar:
        if self.nombre is None and self.sql is None:
            raise ValueError("Indica nombre o sql.")
        return self


class PedidoAcceso(_Pedido):
    permiso: Permiso


def rutas_guardadas(guardadas: Guardadas, consola: Consola) -> APIRouter:
    """``consola`` es la de ``/historico/consola``: las dos rutas se reparten los mismos turnos."""
    rutas = APIRouter(prefix="/guardadas")

    @rutas.post("", status_code=201)
    def guardar(p: PedidoGuardar, http: Request) -> dict[str, Any]:
        """El dueño es quien la guarda. No se revisa si corre."""
        return guardadas.guardar(cuenta_actual(http), p.nombre, p.sql)

    @rutas.get("")
    def listar(http: Request) -> dict[str, Any]:
        """Las propias y las compartidas; el administrador principal, todas. Sin el SQL."""
        return guardadas.listar(cuenta_actual(http))

    @rutas.get("/{id_guardada}")
    def abrir(id_guardada: _Id, http: Request) -> dict[str, Any]:
        return guardadas.abrir(cuenta_actual(http), id_guardada)

    @rutas.patch("/{id_guardada}")
    def cambiar(id_guardada: _Id, p: PedidoCambiar, http: Request) -> dict[str, Any]:
        return guardadas.cambiar(cuenta_actual(http), id_guardada, p.version, p.nombre, p.sql)

    @rutas.delete("/{id_guardada}", status_code=204)
    def borrar(id_guardada: _Id, version: int, http: Request, confirmar: bool = False) -> Response:
        if not confirmar:
            raise ErrorEscenario(422, "falta_confirmar", "Borrar una consulta guardada no se puede deshacer, y quienes "
                                                         "tenían acceso también la pierden. Para borrarla, confirma.")
        guardadas.borrar(cuenta_actual(http), id_guardada, version)
        return Response(status_code=204)

    @rutas.post("/{id_guardada}/correr")
    def correr(id_guardada: _Id, http: Request) -> dict[str, Any]:
        """Por la consola de siempre, que la revisa entera cada vez. Con ``def``, en su propio hilo."""
        sql, version = guardadas.para_correr(cuenta_actual(http), id_guardada)
        return {**consola.correr(sql), "version": version}

    @rutas.put("/{id_guardada}/accesos/{cuenta}")
    def dar_acceso(id_guardada: _Id, cuenta: _Id, p: PedidoAcceso, http: Request) -> dict[str, Any]:
        return guardadas.dar_acceso(cuenta_actual(http), id_guardada, cuenta, p.permiso)

    @rutas.delete("/{id_guardada}/accesos/{cuenta}")
    def quitar_acceso(id_guardada: _Id, cuenta: _Id, http: Request) -> dict[str, Any]:
        return guardadas.quitar_acceso(cuenta_actual(http), id_guardada, cuenta)

    return rutas
