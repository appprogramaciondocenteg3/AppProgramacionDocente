"""Rutas que editan ``/escenarios/{id}``: HTTP ⇄ ``ediciones``. specs/escenario-edicion/SPEC.md.

Los textos son ``Texto``: uno con un sustituto UTF-16 suelto es un 422 y no llega a guardarse.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query
from pydantic import Field, StrictBool, StrictInt

from app.escenarios import ediciones, servicio
from app.escenarios.almacen import Almacen
from app.escenarios.rutas_consultas import Actividad, Bloque, Indice, Pedido, Sala, Texto


class ClaseDelBloque(Pedido):
    paralelo: Texto
    columna: Indice


class _DeClase(ClaseDelBloque):
    bloque: Bloque


class Mover(Pedido):
    """Sin ``excepcion`` (espera el ingreso, 13d) ni ``profesorSupuesto`` (equipo, 2026-12-17): son un 422."""

    tipo: Literal["mover"]
    paralelo: Texto
    bloqueDesde: Bloque  # noqa: N815 — nombres de la API
    columna: Indice | None = None
    destino: Bloque
    salaDestino: Sala  # noqa: N815


class CambiarSala(_DeClase):
    tipo: Literal["sala"]
    salaDestino: Sala  # noqa: N815


class Agregar(Pedido):
    tipo: Literal["agregar"]
    paralelo: Texto
    actividad: Actividad
    destino: Bloque
    salaDestino: Sala  # noqa: N815


class CambiarActividad(_DeClase):
    tipo: Literal["actividad"]
    actividad: Actividad


class AlternarA3(_DeClase):
    tipo: Literal["a3"]


class Eliminar(_DeClase):
    tipo: Literal["eliminar"]


class Intercambio(Pedido):
    tipo: Literal["intercambio"]
    bloque: Bloque
    a: ClaseDelBloque
    b: ClaseDelBloque


class InvertirProfesores(Pedido):
    tipo: Literal["profesores"]
    paralelo: Texto


class EliminarVarios(Pedido):
    tipo: Literal["eliminarVarios"]
    fuera: list[Texto] = []
    reservas: list[Texto] = []


class Disponibilidad(Pedido):
    tipo: Literal["disponibilidad"]
    sigla: Texto
    bloque: Bloque


class CorregirProfesor(Pedido):
    """Sesión 13f (V-10): los profesores de una actividad del paralelo, cada nombre por separado."""

    tipo: Literal["profesor"]
    paralelo: Texto
    actividad: Actividad
    profesores: Annotated[list[Texto], Field(max_length=20)]


Cambio = Annotated[Mover | CambiarSala | Agregar | CambiarActividad | AlternarA3 | Eliminar | Intercambio
                   | InvertirProfesores | EliminarVarios | Disponibilidad | CorregirProfesor,
                   Field(discriminator="tipo")]


class PedidoVersion(Pedido):
    version: StrictInt


class PedidoCambio(PedidoVersion):
    cambio: Cambio


class PedidoFotografia(PedidoVersion):
    usarBusquedaLocal: StrictBool | None = None  # noqa: N815


def agregar_ediciones(rutas: APIRouter, carpeta: Callable[[], Almacen]) -> None:
    """Agrega las ediciones a ``rutas`` (``/escenarios``). ``carpeta`` da el almacén o lanza su 503."""

    @rutas.post("/{id_escenario}/cambios")
    def aplicar(id_escenario: str, p: PedidoCambio) -> dict[str, Any]:
        """Aplica un cambio, lo guarda y devuelve el escenario."""
        return servicio.vista_escenario(ediciones.aplicar(carpeta(), id_escenario, p.version, p.cambio.model_dump()))

    @rutas.post("/{id_escenario}/deshacer")
    def deshacer(id_escenario: str, p: PedidoVersion) -> dict[str, Any]:
        """Deshace el último cambio o la última regeneración."""
        return servicio.vista_escenario(ediciones.deshacer(carpeta(), id_escenario, p.version))

    @rutas.post("/{id_escenario}/fotografia")
    def regenerar(id_escenario: str, p: PedidoFotografia) -> dict[str, Any]:
        """Reparte de nuevo a todos los alumnos sobre el horario de ahora."""
        return servicio.vista_escenario(
            ediciones.regenerar_fotografia(carpeta(), id_escenario, p.version, p.usarBusquedaLocal))

    @rutas.get("/{id_escenario}/ediciones")
    def opciones(id_escenario: str, paralelo: str, bloque: Annotated[Bloque, Query()],
                 columna: Annotated[Indice, Query()]) -> dict[str, Any]:
        """Las salas libres del mismo bloque y si se puede invertir a los profesores de la clase."""
        e = carpeta().obtener(id_escenario)
        return {"escenarioId": e.id, "version": e.version, **ediciones.opciones(e, paralelo, bloque, columna)}
