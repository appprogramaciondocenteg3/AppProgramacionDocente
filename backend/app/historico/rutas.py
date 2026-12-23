"""Rutas de ``/historico``: HTTP ⇄ ``servicio``. Solo para administradores: no están en
``cuentas/permisos.py``. specs/historico-base/SPEC.md."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, ConfigDict, StrictInt

from app.escenarios.almacen import Almacen
from app.escenarios.modelo import ErrorEscenario
from app.historico.servicio import Historico


class PedidoArchivar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    escenarioId: str  # noqa: N815 — nombre de la API
    version: StrictInt
    periodo: str


def instalar_historico(app: FastAPI, historico: Historico, almacen: Almacen | None) -> None:
    """Agrega las rutas. Sin ``BD_RUTA`` no se instalan: la guardia ya responde 503 a todo."""
    rutas = APIRouter(prefix="/historico")

    @rutas.post("/cargas", status_code=201)
    def archivar(pedido: PedidoArchivar) -> dict[str, Any]:
        """Archiva el escenario para un periodo; la carga anterior de ese periodo deja de ser la vigente."""
        if almacen is None:
            raise ErrorEscenario(503, "sin_carpeta",
                                 "El servidor no tiene dónde guardar escenarios: falta configurar ESCENARIOS_DIR.")
        return historico.archivar(almacen, pedido.escenarioId, pedido.version, pedido.periodo)

    @rutas.get("/cargas")
    def listar() -> dict[str, Any]:
        return {"cargas": historico.cargas()}

    app.include_router(rutas)
