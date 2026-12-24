"""Punto de entrada de la API: /salud, /importar (Sesión 13a), /escenarios (Sesión 13b), /sesion y
/cuentas (Sesión 13d), /historico (Sesión BD1), /acciones (Sesión BD6) y /alumnos (Sesión BD2).

``ESCENARIOS_DIR`` es la carpeta donde se guardan los escenarios, fuera del repositorio. Sin
ella, /escenarios responde 503 y lo demás funciona. specs/escenario/SPEC.md, «Persistencia».
``BD_RUTA`` es la carpeta de las bases, también fuera del repositorio: las cuentas y el histórico. Sin ella,
todo responde 503 salvo /salud, porque nada se usa sin entrar. specs/ingreso/SPEC.md.
"""

import hashlib
import os
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Annotated, Any, Protocol

from fastapi import APIRouter, FastAPI, File, Form, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.cuentas.acciones import Acciones
from app.cuentas.rutas import instalar_cuentas
from app.cuentas.servicio import Cuentas
from app.escenarios import Almacen, instalar
from app.escenarios.modelo import utf8
from app.historico import claude
from app.historico.alumnos import Alumnos
from app.historico.ia import Pedir
from app.historico.rutas import instalar_historico
from app.historico.rutas_alumnos import instalar_alumnos
from app.historico.servicio import Historico
from app.validacion import mensaje_de_validacion
from app.importacion import ResultadoImportacion, importar_xlsx
from app.importacion.alumnos import ResultadoAlumnos, importar_alumnos
from app.importacion.informe import Informe
from motor.catalogo import SIGLAS_CON_GUION

LIMITE_BYTES = 15 * 1024 * 1024  # [PROP] specs/importacion/SPEC.md, «Límites»

rutas = APIRouter()


@rutas.get("/salud")
def salud() -> dict[str, str]:
    """Responde si el servidor está en pie."""
    return {"estado": "ok"}


def _siglas(texto: str | None) -> tuple[str, ...]:
    """«FIN100-14, ABC10-2» → ``("FIN100-14", "ABC10-2")``; sin el campo, o sin ninguna sigla, el
    valor por defecto (E2 y R5)."""
    return tuple(s.strip() for s in (texto or "").split(",") if s.strip()) or SIGLAS_CON_GUION


def _error(estado: int, codigo: str, mensaje: str) -> JSONResponse:
    aviso = {"nivel": "error", "codigo": codigo, "hoja": "", "celda": "", "mensaje": mensaje, "texto": ""}
    informe = {"cargada": False, "errores": [aviso], "avisos": [], "hojas": [], "hojasNoLeidas": [],
               "aprobacion": None}
    return JSONResponse(status_code=estado, content={"cargada": False, "informe": informe})


class _Leido(Protocol):
    informe: Informe
    huella: str | None


async def _leer_subida[R: _Leido](archivo: UploadFile, leer: Callable[[bytes], R]) -> R | JSONResponse:
    """Lee y valida la subida: el resultado con sus datos, o la respuesta 413 o 422 con el informe."""
    contenido = await archivo.read(LIMITE_BYTES + 1)
    if len(contenido) > LIMITE_BYTES:
        return _error(413, "archivo_demasiado_grande", "El archivo pasa de 15 MB.")
    resultado = await run_in_threadpool(leer, contenido)
    if not resultado.informe.cargada:
        informe = resultado.informe.a_dict()
        estado = 413 if any(e["codigo"] == "archivo_demasiado_grande" for e in informe["errores"]) else 422
        return JSONResponse(status_code=estado, content={"cargada": False, "informe": informe})
    resultado.huella = hashlib.sha256(contenido).hexdigest()  # solo aquí están los bytes (Sesión BD1)
    return resultado


async def _importar(archivo: UploadFile, siglas_con_guion: str | None) -> ResultadoImportacion | JSONResponse:
    return await _leer_subida(archivo, lambda b: importar_xlsx(b, _siglas(siglas_con_guion)))


async def _importar_alumnos(archivo: UploadFile, columna_ingreso: str, columna_promedio: str | None,
                            siglas_con_guion: str | None) -> ResultadoAlumnos | JSONResponse:
    return await _leer_subida(archivo, lambda b: importar_alumnos(b, columna_ingreso, columna_promedio,
                                                                  _siglas(siglas_con_guion)))


@rutas.post("/importar", responses={413: {"description": "Archivo demasiado grande"},
                                    422: {"description": "La carga se detuvo: ver informe.errores"}})
async def importar(archivo: Annotated[UploadFile, File(description="La planilla descargada como XLSX")],
                   siglas_con_guion: Annotated[str | None, Form()] = None) -> Any:
    """Importa la planilla (XLSX) y devuelve el informe de validación (HANDOFF §9.1).

    200 si se cargó (aunque haya avisos), 422 si un error la detuvo, 413 si pasa de 15 MB.
    Los datos limpios no viajan en la respuesta: los guarda el escenario (POST /escenarios/importar).
    """
    resultado = await _importar(archivo, siglas_con_guion)
    if isinstance(resultado, JSONResponse):
        return resultado
    return {"cargada": True, "informe": resultado.informe.a_dict(), "resumen": resultado.resumen}


async def _pedido_mal_formado(_: Request, error: RequestValidationError) -> JSONResponse:
    """El 422 de FastAPI sin repetir el valor recibido: un ``NaN`` no cabe en JSON y daba un 500.

    Desde la Sesión 13h trae además ``codigo`` (``pedido_mal_formado``) y ``mensaje``, en español, como
    los demás errores de la API (specs/pedidos-pantallas). ``detail`` sigue igual."""
    errores = error.errors()
    detalle = [{"type": e["type"], "loc": [utf8(x) if isinstance(x, str) else x for x in e["loc"]],
                "msg": utf8(e["msg"])} for e in errores]
    return JSONResponse(status_code=422, content={"detail": detalle, "codigo": "pedido_mal_formado",
                                                  "mensaje": mensaje_de_validacion(errores)})


def crear_app(carpeta_escenarios: str | Path | None = None, carpeta_bd: str | Path | None = None,
              entorno_ia: Mapping[str, str] | None = None, pedir_ia: Pedir = claude.pedir) -> FastAPI:
    """La aplicación, con los escenarios en ``carpeta_escenarios`` y las bases en ``carpeta_bd``.
    ``entorno_ia`` trae las variables ``IA_*`` (specs/historico-ia); sin ellas, solo la IA no funciona.
    ``ValueError`` si una carpeta está dentro del repositorio: tienen datos reales."""
    nueva = FastAPI(title="Programación Docente PUCV")
    nueva.include_router(rutas)
    nueva.add_exception_handler(RequestValidationError, _pedido_mal_formado)  # type: ignore[arg-type]
    almacen = Almacen(carpeta_escenarios) if carpeta_escenarios else None
    cuentas = Cuentas(carpeta_bd) if carpeta_bd else None
    if carpeta_bd and cuentas:
        historico = Historico(carpeta_bd)
        instalar(nueva, almacen, _importar, Acciones(cuentas.base), historico.archivados)
        instalar_historico(nueva, historico, almacen, cuentas.base, entorno_ia or {}, pedir_ia)
        instalar_alumnos(nueva, Alumnos(historico.base), Acciones(cuentas.base), _importar_alumnos)
    else:
        instalar(nueva, almacen, _importar)
    instalar_cuentas(nueva, cuentas)
    return nueva


app = crear_app(os.environ.get("ESCENARIOS_DIR"), os.environ.get("BD_RUTA"), os.environ)
