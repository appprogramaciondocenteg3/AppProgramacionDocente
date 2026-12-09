"""API de escenarios: importar, ver, evaluar, sugerir, aplicar y exportar.

Traduce HTTP ⇄ casos de uso; sin reglas de negocio. Unidades:
- ``resumen`` ya viene por semestre (el motor lo divide por R, como el código antiguo);
- los inscritos de cada paralelo y los deltas de un movimiento van en alumnos simulados: la interfaz
  los divide por ``replicas`` (R).
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from app.contenedor import Contenedor
from app.exportacion.formato_prop import FORMATOS
from app.http.dependencias import obtener_contenedor
from app.http.json import a_json
from app.importacion.fuente import FuenteArchivos
from motor.aplicacion.escenario import Escenario
from motor.dominio.config import Config
from motor.dominio.normalizacion import es_externo
from motor.dominio.semana import TOTAL_BLOQUES, etiqueta_bloque, id_bloque

router = APIRouter(prefix="/escenarios", tags=["escenarios"])
ContenedorDep = Annotated[Contenedor, Depends(obtener_contenedor)]
MAX_SUBIDA = 20 * 1024 * 1024  # 20 MB entre todos los archivos de una importación


class Pedido(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class PedidoEvaluar(Pedido):
    paralelo: str
    bloque_desde: int = Field(ge=0, lt=TOTAL_BLOQUES)
    bloque_hasta: int = Field(ge=0, lt=TOTAL_BLOQUES)
    reubicar: bool = True


class PedidoSugerencias(Pedido):
    paralelo: str
    bloque_desde: int = Field(ge=0, lt=TOTAL_BLOQUES)
    reubicar: bool = True
    limite: int = Field(default=35, ge=1, le=TOTAL_BLOQUES)


class PedidoMovimiento(Pedido):
    paralelo: str
    bloque_desde: int = Field(ge=0, lt=TOTAL_BLOQUES)
    bloque_hasta: int = Field(ge=0, lt=TOTAL_BLOQUES)
    sala: str
    version: int


def vista(e: Escenario) -> dict[str, Any]:
    """Todo lo que la interfaz muestra de un escenario: semana, salas, clases, paralelos y cifras."""
    sim, datos = e.simulacion, e.datos
    cat = sim.catalogo
    protegidos = {id_bloque(b.etiqueta) for b in datos.bloques if b.protegido}
    clases = [{"paralelo": x.paralelo, "bloque": x.bloque, "sala": x.sala_columna, "actividad": x.actividad,
               "profesores": x.profesor, "pideA3": x.sala == "A3*", "replica": x.replica, "excluida": False}
              for x in cat.entradas]
    clases += [{"paralelo": x.paralelo or x.texto, "bloque": x.bloque, "sala": x.sala, "actividad": "",
                "profesores": "", "pideA3": False, "replica": False, "excluida": True} for x in cat.excluidas]
    asignatura_de = {p: a for a, ps in cat.asignatura_paralelos.items() for p in ps}
    return {
        "escenarioId": e.id,
        "version": e.version,
        "replicas": e.config.replicas,
        "bloques": [{"id": i, "etiqueta": etiqueta_bloque(i), "protegido": i in protegidos}
                    for i in range(TOTAL_BLOQUES)],
        "salas": [{"nombre": s.nombre, "capacidad": s.capacidad, "genesis": s.genesis, "replicaDe": s.replica_de}
                  for s in sorted(datos.salas, key=lambda s: s.columna_planilla)],
        "clases": clases,
        "paralelos": [{"paralelo": p, "asignatura": asignatura_de.get(p, ""), "bloques": cat.bloques_por_paralelo[p],
                       "inscritos": sim.ocupacion.get(p, 0), "externo": es_externo(p)} for p in cat.paralelos],
        "asignaturas": [{"clave": a.clave, "nombre": a.nombre, "semestre": a.semestre}
                        for a in datos.asignaturas or ()],
        "resumen": a_json(sim.resumen),
    }


@router.post("/importar", status_code=201)
async def importar(contenedor: ContenedorDep, archivos: Annotated[list[UploadFile], File()],
                   replicas: Annotated[int, Form(ge=1, le=1000)] = 20) -> JSONResponse:
    leidos, total = [], 0
    for archivo in archivos:
        contenido = await archivo.read(MAX_SUBIDA + 1 - total)
        total += len(contenido)
        if total > MAX_SUBIDA:
            raise HTTPException(413, "Los archivos pesan más de 20 MB en total.")
        leidos.append((archivo.filename or "archivo", contenido))
    r = contenedor.importar_datos.ejecutar(FuenteArchivos(leidos), Config(replicas=replicas))
    cuerpo = {"escenarioId": r.escenario.id if r.escenario else None,
              "version": r.escenario.version if r.escenario else None, "informe": a_json(r.informe)}
    return JSONResponse(cuerpo, status_code=201 if r.escenario else 422)


@router.get("/{id_escenario}")
def ver(contenedor: ContenedorDep, id_escenario: str) -> dict[str, Any]:
    return vista(contenedor.consultar_escenario.ejecutar(id_escenario))


@router.post("/{id_escenario}/evaluar")
def evaluar(contenedor: ContenedorDep, id_escenario: str, pedido: PedidoEvaluar) -> dict[str, Any]:
    ev = contenedor.evaluar_movimiento.ejecutar(id_escenario, pedido.paralelo, pedido.bloque_desde,
                                                pedido.bloque_hasta, pedido.reubicar)
    return {"resumen": a_json(ev.resumen), "salas": a_json(ev.salas), "estudiantes": ev.estudiantes}


@router.post("/{id_escenario}/sugerencias")
def sugerir(contenedor: ContenedorDep, id_escenario: str, pedido: PedidoSugerencias) -> dict[str, Any]:
    lista = contenedor.sugerir_destinos.ejecutar(id_escenario, pedido.paralelo, pedido.bloque_desde,
                                                 pedido.reubicar, pedido.limite)
    return {"sugerencias": a_json(lista)}


@router.post("/{id_escenario}/movimientos")
def aplicar(contenedor: ContenedorDep, id_escenario: str, pedido: PedidoMovimiento) -> dict[str, Any]:
    r = contenedor.aplicar_movimiento.ejecutar(id_escenario, pedido.version, pedido.paralelo, pedido.bloque_desde,
                                               pedido.bloque_hasta, pedido.sala)
    return {"escenario": vista(r.escenario), "alumnosQueCambian": r.alumnos_que_cambian,
            "deltaAlumnosConChoque": r.delta_alumnos_con_choque, "notaReplica": r.nota_replica}


@router.get("/{id_escenario}/exportar")
def exportar(contenedor: ContenedorDep, id_escenario: str,
             formato: Annotated[str, Query(pattern="^(csv|xlsx)$")] = "xlsx") -> Response:
    archivo = contenedor.exportar.ejecutar(id_escenario, FORMATOS[formato])
    return Response(archivo.contenido, media_type=archivo.tipo_mime,
                    headers={"Content-Disposition": f'attachment; filename="{archivo.nombre}"'})
