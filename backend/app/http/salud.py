"""GET /salud: el servicio responde y recorre todas las capas."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from app.contenedor import Contenedor
from app.http.dependencias import obtener_contenedor

router = APIRouter()


class RespuestaSalud(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    estado: str
    escenarios_en_memoria: int
    bloques_por_semana: int


@router.get("/salud", response_model=RespuestaSalud, response_model_by_alias=True)
def salud(contenedor: Annotated[Contenedor, Depends(obtener_contenedor)]) -> RespuestaSalud:
    r = contenedor.consultar_salud.ejecutar()
    return RespuestaSalud(estado="ok", escenarios_en_memoria=r.escenarios_en_memoria,
                          bloques_por_semana=r.bloques_por_semana)
