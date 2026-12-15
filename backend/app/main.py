"""Punto de entrada de la API: /salud y la importación de la planilla (Sesión 13a)."""

from typing import Annotated, Any

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from app.importacion import importar_xlsx
from motor.catalogo import SIGLAS_CON_GUION

LIMITE_BYTES = 15 * 1024 * 1024  # [PROP] specs/importacion/SPEC.md, «Límites»

app = FastAPI(title="Programación Docente PUCV")


@app.get("/salud")
def salud() -> dict[str, str]:
    """Responde si el servidor está en pie."""
    return {"estado": "ok"}


def _siglas(texto: str | None) -> tuple[str, ...]:
    """«FIN100-14, ABC10-2» → ``("FIN100-14", "ABC10-2")``; sin el campo, el valor por defecto (E2)."""
    if texto is None:
        return SIGLAS_CON_GUION
    return tuple(s.strip() for s in texto.split(",") if s.strip())


def _error(estado: int, codigo: str, mensaje: str) -> JSONResponse:
    aviso = {"nivel": "error", "codigo": codigo, "hoja": "", "celda": "", "mensaje": mensaje, "texto": ""}
    informe = {"cargada": False, "errores": [aviso], "avisos": [], "hojas": [], "hojasNoLeidas": [],
               "aprobacion": None}
    return JSONResponse(status_code=estado, content={"cargada": False, "informe": informe})


@app.post("/importar", responses={413: {"description": "Archivo demasiado grande"},
                                  422: {"description": "La carga se detuvo: ver informe.errores"}})
async def importar(archivo: Annotated[UploadFile, File(description="La planilla descargada como XLSX")],
                   siglas_con_guion: Annotated[str | None, Form()] = None) -> Any:
    """Importa la planilla (XLSX) y devuelve el informe de validación (HANDOFF §9.1).

    200 si se cargó (aunque haya avisos), 422 si un error la detuvo, 413 si pasa de 15 MB.
    Los datos limpios no viajan en la respuesta: los guarda el escenario (Sesión 13b).
    """
    contenido = await archivo.read(LIMITE_BYTES + 1)
    if len(contenido) > LIMITE_BYTES:
        return _error(413, "archivo_demasiado_grande", "El archivo pasa de 15 MB.")
    resultado = await run_in_threadpool(importar_xlsx, contenido, _siglas(siglas_con_guion))
    informe = resultado.informe.a_dict()
    if not resultado.informe.cargada:
        estado = 413 if any(e["codigo"] == "archivo_demasiado_grande" for e in informe["errores"]) else 422
        return JSONResponse(status_code=estado, content={"cargada": False, "informe": informe})
    return {"cargada": True, "informe": informe, "resumen": resultado.resumen}
