"""Rutas de ``/alumnos``: HTTP ⇄ ``importacion.alumnos`` y ``alumnos``. Solo para administradores: no están en
``cuentas/permisos.py``. Ninguna respuesta lleva un RUT ni un promedio. specs/alumnos-periodo/SPEC.md."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, File, Form, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from app.cuentas.acciones import Acciones
from app.cuentas.guardia import cuenta_actual
from app.cuentas.modelo import Cuenta
from app.escenarios.modelo import ErrorEscenario
from app.historico.alumnos import Alumnos, validar_contra_planilla, validar_periodo
from app.importacion.alumnos import COLUMNA_INGRESO, ResultadoAlumnos

Leer = Callable[[UploadFile, str, str | None, str | None], Awaitable[ResultadoAlumnos | JSONResponse]]


def instalar_alumnos(app: FastAPI, alumnos: Alumnos, acciones: Acciones, leer: Leer) -> None:
    """Agrega las rutas. Sin ``BD_RUTA`` no se instalan: la guardia ya responde 503 a todo."""
    rutas = APIRouter(prefix="/alumnos")

    def guardar(cuenta: Cuenta, periodo: str, leido: ResultadoAlumnos, reemplazar: bool) -> dict[str, Any]:
        with acciones.anotar(cuenta, "cargar_alumnos") as detalle:
            r = alumnos.guardar(periodo, leido.alumnos, leido.huella or "", reemplazar)
            detalle.update(periodo=periodo)
        return {**r, "informe": leido.informe.a_dict()}

    @rutas.post("/importar", status_code=201)
    async def importar(http: Request, archivo: Annotated[UploadFile, File(description="El archivo de alumnos, en XLSX")],
                       periodo: Annotated[str, Form(description="El que cursan los alumnos, no el que se planifica")],
                       columna_ingreso: Annotated[str | None, Form()] = None,
                       columna_promedio: Annotated[str | None, Form()] = None,
                       siglas_con_guion: Annotated[str | None, Form()] = None,
                       reemplazar: Annotated[bool, Form()] = False) -> Any:
        """Guarda los alumnos de un periodo en el histórico, con su RUT (V-26). La predicción no los usa."""
        cuenta = cuenta_actual(http)
        validar_periodo(periodo)
        ingreso = (columna_ingreso or "").strip() or COLUMNA_INGRESO
        if not ingreso:
            raise ErrorEscenario(422, "falta_columna_ingreso", "Indica cómo se llama la columna con el año de ingreso.")
        leido = await leer(archivo, ingreso, (columna_promedio or "").strip() or None, siglas_con_guion)
        if isinstance(leido, JSONResponse):
            return leido
        validar_contra_planilla(periodo, leido.planifica)
        return await run_in_threadpool(guardar, cuenta, periodo, leido, reemplazar)

    @rutas.get("/cargas")
    def listar() -> dict[str, Any]:
        return {"cargas": alumnos.cargas()}

    @rutas.delete("/cargas/{periodo}")
    def quitar(periodo: str, http: Request, confirmar: bool = False) -> dict[str, Any]:
        """Quita los alumnos de un periodo, con su RUT. El horario archivado de ese periodo no se toca."""
        validar_periodo(periodo)
        if not confirmar:
            raise ErrorEscenario(422, "falta_confirmar", "Quitar los alumnos de un periodo no se puede deshacer desde la app: "
                                                         "habría que cargar el archivo de nuevo. Para quitarlos, confirma.")
        with acciones.anotar(cuenta_actual(http), "quitar_alumnos") as detalle:
            r = alumnos.quitar(periodo)
            detalle.update(periodo=periodo)
        return r

    app.include_router(rutas)
