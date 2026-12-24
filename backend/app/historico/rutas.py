"""Rutas de ``/historico``: HTTP ⇄ ``servicio``, ``consola`` e ``ia``. Solo para administradores: no están en
``cuentas/permisos.py``. specs/historico-base, specs/historico-consola y specs/historico-ia."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, Path, Request
from pydantic import BaseModel, ConfigDict, StrictInt

from app.cuentas.acciones import Acciones
from app.cuentas.base import Base as BaseCuentas
from app.cuentas.guardia import cuenta_actual
from app.escenarios.almacen import Almacen
from app.escenarios.modelo import ErrorEscenario
from app.historico.consola import Consola, esquema
from app.historico.guardadas import Guardadas
from app.historico.ia import Ia, Pedir
from app.historico.rutas_guardadas import rutas_guardadas
from app.historico.servicio import Historico


class PedidoArchivar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    escenarioId: str  # noqa: N815 — nombre de la API
    version: StrictInt
    periodo: str


class PedidoConsola(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sql: str


class PedidoIa(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pregunta: str


def instalar_historico(app: FastAPI, historico: Historico, almacen: Almacen | None, base_cuentas: BaseCuentas,
                       entorno_ia: Mapping[str, str], pedir_ia: Pedir) -> None:
    """Agrega las rutas. ``base_cuentas`` es ``app.db``, donde van las consultas guardadas, el gasto de la IA y quién archivó o quitó. Sin ``BD_RUTA`` no se instalan: la guardia ya responde 503 a todo."""
    rutas = APIRouter(prefix="/historico")
    acciones = Acciones(base_cuentas)

    @rutas.post("/cargas", status_code=201)
    def archivar(pedido: PedidoArchivar, http: Request) -> dict[str, Any]:
        """Archiva el escenario para un periodo; la carga anterior de ese periodo deja de ser la vigente."""
        if almacen is None:
            raise ErrorEscenario(503, "sin_carpeta",
                                 "El servidor no tiene dónde guardar escenarios: falta configurar ESCENARIOS_DIR.")
        with acciones.anotar(cuenta_actual(http), "archivar") as detalle:
            r = historico.archivar(almacen, pedido.escenarioId, pedido.version, pedido.periodo)
            detalle.update(escenario=pedido.escenarioId, version=pedido.version, carga=r["carga"], periodo=r["periodo"])
        return r

    @rutas.get("/cargas")
    def listar() -> dict[str, Any]:
        return {"cargas": historico.cargas()}

    @rutas.delete("/cargas/{carga}")
    def quitar(carga: Annotated[int, Path(ge=1, le=2**53)], http: Request, confirmar: bool = False) -> dict[str, Any]:
        """Quita una carga archivada por error. Si era la vigente, el periodo queda sin carga (Sesión BD6)."""
        if not confirmar:
            raise ErrorEscenario(422, "falta_confirmar", "Quitar una carga del histórico no se puede deshacer desde la app. "
                                 "Si es la vigente, su periodo queda sin carga. Para quitarla, confirma.")
        with acciones.anotar(cuenta_actual(http), "quitar_carga") as detalle:
            r = historico.quitar(carga)
            detalle.update(escenario=r["escenarioId"], version=r["version"], carga=carga, periodo=r["periodo"])
        return r

    consola = Consola(historico.base)

    @rutas.post("/consola")
    def correr(pedido: PedidoConsola) -> dict[str, Any]:
        """Corre una consulta de solo lectura. Con ``def``, en su propio hilo: no detiene a los demás."""
        return consola.correr(pedido.sql)

    @rutas.get("/esquema")
    def ver_esquema() -> dict[str, Any]:
        return esquema()

    ia = Ia(base_cuentas, consola, entorno_ia, pedir_ia)

    @rutas.post("/ia")
    def preguntar(pedido: PedidoIa) -> dict[str, Any]:
        """De una pregunta a un script SQL, que no se corre (V-25). Con ``def``: espera a la IA en su propio hilo."""
        return ia.responder(pedido.pregunta)

    rutas.include_router(rutas_guardadas(Guardadas(base_cuentas), consola))  # la misma consola: comparten los turnos
    app.include_router(rutas)
