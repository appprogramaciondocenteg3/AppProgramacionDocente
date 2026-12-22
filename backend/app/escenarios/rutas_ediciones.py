"""Rutas que editan ``/escenarios/{id}``: HTTP ⇄ ``ediciones``. specs/escenario-edicion/SPEC.md.

Los textos son ``Texto``: uno con un sustituto UTF-16 suelto es un 422 y no llega a guardarse.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, Request
from pydantic import Field, StrictBool, StrictInt

from app.cuentas.guardia import cuenta_de, ve_personas
from app.cuentas.modelo import sin_permiso
from app.escenarios import ediciones, servicio
from app.escenarios.almacen import Almacen
from app.escenarios.rutas_consultas import Actividad, Bloque, Indice, Pedido, Sala, Texto


class ClaseDelBloque(Pedido):
    paralelo: Texto
    columna: Indice


class _DeClase(ClaseDelBloque):
    bloque: Bloque


class Excepcion(Pedido):
    """La confirmación de un administrador para la clave protegida (Sesión 13d). Quién y cuándo los pone el
    servidor: pedirlos es un 422."""

    motivo: Annotated[Texto, Field(max_length=500)] | None = None


class Mover(Pedido):
    """Sin ``profesorSupuesto`` (equipo, 2026-12-17): es un 422."""

    tipo: Literal["mover"]
    paralelo: Texto
    bloqueDesde: Bloque  # noqa: N815 — nombres de la API
    columna: Indice | None = None
    destino: Bloque
    salaDestino: Sala  # noqa: N815
    excepcion: Excepcion | None = None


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
    def aplicar(id_escenario: str, p: PedidoCambio, pedido: Request) -> dict[str, Any]:
        """Aplica un cambio, lo guarda y devuelve el escenario."""
        cambio = p.cambio.model_dump()
        if cambio.get("excepcion") is not None:  # el motor no comprueba roles (RC2)
            cuenta = cuenta_de(pedido)
            if cuenta is None or not cuenta.es_administrador:
                raise sin_permiso()
            # La persona (V-15). Quien no es administrador recibe el rol: ``servicio.cambio_visible``.
            cambio["excepcion"] |= {"autorizadoPor": cuenta.correo, "fecha": servicio.ahora()}
        return servicio.vista_escenario(ediciones.aplicar(carpeta(), id_escenario, p.version, cambio),
                                        ve_personas(pedido))

    @rutas.post("/{id_escenario}/deshacer")
    def deshacer(id_escenario: str, p: PedidoVersion, pedido: Request) -> dict[str, Any]:
        """Deshace el último cambio o la última regeneración."""
        return servicio.vista_escenario(ediciones.deshacer(carpeta(), id_escenario, p.version), ve_personas(pedido))

    @rutas.post("/{id_escenario}/fotografia")
    def regenerar(id_escenario: str, p: PedidoFotografia, pedido: Request) -> dict[str, Any]:
        """Reparte de nuevo a todos los alumnos sobre el horario de ahora."""
        return servicio.vista_escenario(
            ediciones.regenerar_fotografia(carpeta(), id_escenario, p.version, p.usarBusquedaLocal),
            ve_personas(pedido))

    @rutas.get("/{id_escenario}/ediciones")
    def opciones(id_escenario: str, paralelo: str, bloque: Annotated[Bloque, Query()],
                 columna: Annotated[Indice, Query()]) -> dict[str, Any]:
        """Las salas libres del mismo bloque y si se puede invertir a los profesores de la clase."""
        e = carpeta().obtener(id_escenario)
        return {"escenarioId": e.id, "version": e.version, **ediciones.opciones(e, paralelo, bloque, columna)}
