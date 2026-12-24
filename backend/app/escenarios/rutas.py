"""Rutas de ``/escenarios``: HTTP ⇄ ``servicio``. specs/escenario/SPEC.md."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Mapping
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, File, Form, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, model_validator

from app.cuentas.acciones import Acciones
from app.cuentas.guardia import cuenta_actual, ve_personas
from app.escenarios import profesores, servicio
from app.escenarios.almacen import Almacen
from app.escenarios.modelo import ErrorEscenario, Escenario
from app.escenarios.rutas_consultas import agregar
from app.escenarios.rutas_ediciones import agregar_ediciones
from app.escenarios.rutas_exportar import agregar_exportar
from app.importacion import ResultadoImportacion
from motor.metricas import VentanaIdealInvalida

_registro = logging.getLogger(__name__)

Importar = Callable[[UploadFile, "str | None"], Awaitable["ResultadoImportacion | JSONResponse"]]


class CambioConfiguracion(BaseModel):
    model_config = ConfigDict(extra="forbid")  # siglasConGuion no se edita: que no se ignore en silencio
    version: StrictInt
    usarBusquedaLocal: StrictBool | None = None  # noqa: N815 — nombre de la API
    # Sesión 13f: las horas que vale un bloque, para la carga (sin valor por defecto: RC6, pregunta 1)
    horasPorBloque: Annotated[float, Field(strict=True, gt=0, allow_inf_nan=False)] | None = None  # noqa: N815
    # Sesión 13h: true quita horasPorBloque (``null`` en horasPorBloque sigue siendo «no cambiar»)
    quitarHorasPorBloque: StrictBool | None = None  # noqa: N815

    @model_validator(mode="after")
    def _alguno(self) -> CambioConfiguracion:
        if self.quitarHorasPorBloque and self.horasPorBloque is not None:
            raise ValueError("Indica horasPorBloque o quitarHorasPorBloque, no los dos.")
        if self.usarBusquedaLocal is None and self.horasPorBloque is None and not self.quitarHorasPorBloque:
            raise ValueError("Indica usarBusquedaLocal, horasPorBloque o quitarHorasPorBloque.")
        return self


class PedidoPrediccion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: StrictInt
    parametros: dict[str, Any] | None = None


def instalar(app: FastAPI, almacen: Almacen | None, importar: Importar, acciones: Acciones | None = None,
             archivados: Callable[[], Mapping[str, list[dict[str, Any]]] | None] = dict) -> None:
    """Agrega las rutas a ``app``. ``importar`` lee y valida la subida igual que ``POST /importar``;
    sin ``almacen`` (falta ``ESCENARIOS_DIR``) todas responden 503. ``archivados`` da las cargas de cada
    escenario, o ``None`` si el histórico no se puede leer. Sin ``acciones`` (falta ``BD_RUTA``) no hay
    ruta para borrar: la guardia ya responde 503 a todo."""
    rutas = APIRouter(prefix="/escenarios")

    def carpeta() -> Almacen:
        if almacen is None:
            raise ErrorEscenario(503, "sin_carpeta",
                                 "El servidor no tiene dónde guardar escenarios: falta configurar ESCENARIOS_DIR.")
        return almacen

    def base(e: Escenario) -> dict[str, Any]:
        return {"escenarioId": e.id, "version": e.version}

    @rutas.post("/importar", status_code=201)
    async def importar_escenario(archivo: Annotated[UploadFile, File(description="La planilla descargada como XLSX")],
                                 siglas_con_guion: Annotated[str | None, Form()] = None) -> Any:
        """Importa la planilla y crea el escenario. 422 o 413 con el informe si la carga se detiene."""
        destino = carpeta()
        resultado = await importar(archivo, siglas_con_guion)
        if isinstance(resultado, JSONResponse):
            return resultado
        return await run_in_threadpool(lambda: servicio.vista_escenario(servicio.crear(destino, resultado)))

    @rutas.get("")
    def listar() -> dict[str, Any]:
        """Los escenarios guardados y para qué periodos se archivó cada uno (Sesión BD6). La ve también el
        lector: no trae personas."""
        resumenes, ilegibles = carpeta().listar()
        cargas = archivados()
        return {"escenarios": [{"escenarioId": r.id, "version": r.version, "creado": r.creado,
                                "actualizado": r.actualizado, "conPrediccion": r.con_prediccion,
                                "archivado": None if cargas is None else cargas.get(r.id, [])} for r in resumenes],
                "ilegibles": ilegibles}

    if acciones is not None:
        @rutas.delete("/{id_escenario}", status_code=204)
        def borrar(id_escenario: str, version: int, http: Request, confirmar: bool = False) -> None:
            """Borra el escenario. Lo archivado en el histórico no cambia (Sesión BD6)."""
            destino = carpeta()
            if not confirmar:
                raise ErrorEscenario(422, "falta_confirmar", "Borrar un escenario no se puede deshacer desde la app. Lo "
                                     "que se archivó sigue en el histórico. Para borrarlo, confirma.")
            with acciones.anotar(cuenta_actual(http), "borrar_escenario") as detalle:
                destino.borrar(id_escenario, version)
                detalle.update(escenario=id_escenario, version=version)

    @rutas.get("/{id_escenario}")
    def leer(id_escenario: str, pedido: Request) -> dict[str, Any]:
        return servicio.vista_escenario(carpeta().obtener(id_escenario), ve_personas(pedido))

    @rutas.patch("/{id_escenario}/configuracion")
    def configurar(id_escenario: str, cambio: CambioConfiguracion, http: Request) -> dict[str, Any]:
        """Guarda la configuración y, si hay predicción, regenera la fotografía."""
        e = servicio.configurar(carpeta(), id_escenario, cambio.version, cambio.usarBusquedaLocal,
                                cambio.horasPorBloque, bool(cambio.quitarHorasPorBloque))
        return {**base(e), "configuracion": e.configuracion, "fotografia": servicio.vista_fotografia(e),
                "edicion": servicio.vista_edicion(e, ve_personas(http))}

    @rutas.get("/{id_escenario}/prediccion")
    def leer_prediccion(id_escenario: str) -> dict[str, Any]:
        e = carpeta().obtener(id_escenario)
        return {**base(e), "parametros": servicio.parametros_de(e), "prediccion": servicio.vista_prediccion(e),
                "parametrosPorDefecto": servicio.parametros_por_defecto()}

    @rutas.post("/{id_escenario}/prediccion")
    def predecir(id_escenario: str, pedido: PedidoPrediccion, http: Request) -> dict[str, Any]:
        """Genera la predicción y la fotografía. Sin ``parametros`` usa los guardados."""
        e = servicio.predecir(carpeta(), id_escenario, pedido.version, pedido.parametros)
        # ``parametrosPorDefecto``, como en el GET: la pantalla Predicción lee las dos respuestas igual.
        return {**base(e), "parametros": servicio.parametros_de(e), "prediccion": servicio.vista_prediccion(e),
                "parametrosPorDefecto": servicio.parametros_por_defecto(),
                "fotografia": servicio.vista_fotografia(e), "avisos": servicio.avisos(e),
                "edicion": servicio.vista_edicion(e, ve_personas(http))}

    @rutas.get("/{id_escenario}/fotografia")
    def leer_fotografia(id_escenario: str) -> dict[str, Any]:
        e = carpeta().obtener(id_escenario)
        return {**base(e), "fotografia": servicio.vista_fotografia(e)}

    @rutas.get("/{id_escenario}/profesores")
    def leer_profesores(id_escenario: str) -> dict[str, Any]:
        """El profesor de cada actividad de cada paralelo, con su origen, y los casos dudosos (V-10)."""
        e = carpeta().obtener(id_escenario)
        return {**base(e), "actividades": profesores.actividades(e), "dudosos": profesores.dudosos(e)}

    @rutas.get("/{id_escenario}/profesores/carga")
    def leer_carga(id_escenario: str) -> dict[str, Any]:
        """La carga de cada profesor (V-19). Sin ``horasPorBloque``, las horas son ``null``."""
        e = carpeta().obtener(id_escenario)
        return {**base(e), "horasPorBloque": profesores.horas_por_bloque(e), "carga": profesores.carga(e)}

    agregar(rutas, lambda id_escenario: carpeta().obtener(id_escenario))
    agregar_ediciones(rutas, carpeta)
    agregar_exportar(rutas, lambda id_escenario: carpeta().obtener(id_escenario))  # Sesión 13c2

    @app.exception_handler(ErrorEscenario)
    async def responder_error(pedido: Request, error: ErrorEscenario) -> JSONResponse:
        if error.estado == 500:  # la respuesta no dice la causa; el registro sí, sin datos del escenario
            causa = error.__cause__  # con str: el repr de un UnicodeDecodeError trae el contenido del archivo
            _registro.error("%s en %s %s: %s: %s", error.cuerpo["codigo"], pedido.method, pedido.url.path,
                            type(causa).__name__, causa)
        return JSONResponse(status_code=error.estado, content=error.cuerpo)

    @app.exception_handler(VentanaIdealInvalida)
    async def responder_ventana_ideal(pedido: Request, error: VentanaIdealInvalida) -> JSONResponse:
        """Un dato del escenario, no un fallo del servidor (V-23, Sesión 13g). Hoy ninguna ruta deja
        cambiar la ventana ideal: solo llega así si el archivo guardado la trae mal."""
        return JSONResponse(status_code=422, content={
            "codigo": "ventana_ideal_invalida",
            "mensaje": "La ventana ideal del escenario tiene que ser un número de al menos 1."})

    app.include_router(rutas)
