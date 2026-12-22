"""Rutas de exportar de ``/escenarios/{id}`` (Sesión 13c2, A18): HTTP ⇄ ``exportar`` y ``archivos``.

Solo leen el escenario: exportar no vacía los cambios aplicados ni sube la versión.
specs/escenario-exportar/SPEC.md.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr, model_validator

from app.cuentas.guardia import ve_personas
from app.escenarios import archivos, exportar
from app.escenarios.modelo import Escenario
from app.escenarios.rutas_consultas import Sala

IdTabla = Literal["celdas", "marcasA3", "excepciones", "estimacion", "horarios", "semana", "resumen",
                  "ocupacionSalas", "profesores", "configuracion"]
Fuente = Literal["AS", "PROF", "SALA"]
Campo = Literal["UNA", "TIPOSALA", "MAIL", "NOM", "AUD", "CAT1", "CAT2", "TAL", "AYU", "LAB", "PROF", "SALA"]
_LARGO = 10_000  # de una lista de la selección
_TIPOS = {"xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
          "csv": "text/csv; charset=utf-8"}

assert set(IdTabla.__args__) == set(exportar.TABLAS)  # type: ignore[attr-defined]
assert set(Campo.__args__) == set(exportar.CAMPOS)  # type: ignore[attr-defined]


class Seleccion(BaseModel):
    """Lo marcado en la interfaz (``vista``, ``fuentesTabla``, ``camposTabla``) para ``horarios`` y ``semana``.
    ``salas``: la columna Curso de cada sala, desde 1 (la de ``salas`` del escenario), o ``"A3"``."""

    model_config = ConfigDict(extra="forbid")
    asignaturas: Annotated[list[StrictStr], Field(max_length=_LARGO)] = []
    profesores: Annotated[list[StrictStr], Field(max_length=_LARGO)] = []
    salas: Annotated[list[Sala | Literal["A3"]], Field(max_length=_LARGO)] = []
    fuentes: dict[Fuente, StrictBool] = {}
    campos: dict[Campo, StrictBool] = {}
    combinacion: Annotated[list[StrictStr], Field(max_length=_LARGO)] | None = None


class PedidoExportar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tablas: Annotated[list[IdTabla], Field(min_length=1)]
    formato: Literal["xlsx", "csv"] = "xlsx"
    separador: Literal[",", ";"] = ","
    seleccion: Seleccion | None = None

    @model_validator(mode="after")
    def _coherente(self) -> PedidoExportar:
        if len(set(self.tablas)) != len(self.tablas):
            raise ValueError("Cada tabla va una sola vez.")
        if self.formato == "csv" and len(self.tablas) > 1:
            raise ValueError("Un CSV lleva una sola tabla: pide las demás por separado o en XLSX.")
        return self


def _fecha(e: Escenario) -> datetime:
    """La de la última versión del escenario: el mismo escenario da el mismo archivo."""
    return datetime.fromisoformat(e.actualizado)


def agregar_exportar(rutas: APIRouter, obtener: Callable[[str], Escenario]) -> None:
    """Agrega las rutas de exportar a ``rutas`` (``/escenarios``)."""

    @rutas.get("/{id_escenario}/exportar")
    def tablas_exportables(id_escenario: str) -> dict[str, Any]:
        """Las tablas que se pueden exportar y cuántas celdas, marcas A3 y excepciones cambiaron."""
        e = obtener(id_escenario)
        return {"escenarioId": e.id, "version": e.version, "tablas": exportar.disponibles(e),
                "cambios": exportar.conteos(e)}

    @rutas.post("/{id_escenario}/exportar")
    def exportar_archivo(id_escenario: str, p: PedidoExportar, pedido: Request) -> Response:
        """El archivo con las tablas pedidas: XLSX con una hoja por tabla, o CSV de una tabla."""
        e = obtener(id_escenario)
        seleccion = None if p.seleccion is None else p.seleccion.model_dump()
        tablas = exportar.tablas(e, p.tablas, seleccion, ve_personas(pedido))
        if p.formato == "csv":
            contenido = archivos.csv_de(tablas[0], p.separador)
        else:
            contenido = archivos.xlsx(tablas, _fecha(e))
        sufijo = f"-{p.tablas[0]}" if len(p.tablas) == 1 else ""
        nombre = f"escenario-v{e.version}{sufijo}.{p.formato}"
        return Response(contenido, media_type=_TIPOS[p.formato],
                        headers={"Content-Disposition": f'attachment; filename="{nombre}"'})
