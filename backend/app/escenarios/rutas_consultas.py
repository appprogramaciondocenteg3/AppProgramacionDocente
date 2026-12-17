"""Rutas de consulta de ``/escenarios/{id}``: HTTP ⇄ ``consultas`` y ``diagnosticos``.

specs/escenario-consultas/SPEC.md. Los ids de bloque se convierten a entero y se exigen en 0…34
aquí, antes de llamar al motor.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StrictBool, StrictStr

from app.escenarios import consultas, diagnosticos
from app.escenarios.modelo import Escenario

_MAXIMO = 1_000_000  # de una fila, una columna o un Est.: un entero enorme no llega al motor


def _no_bool(v: Any) -> Any:
    if isinstance(v, bool):
        raise ValueError("debe ser un número entero")  # para pydantic, true es 1
    return v


Bloque = Annotated[int, BeforeValidator(_no_bool), Field(ge=0, le=34)]
Indice = Annotated[int, BeforeValidator(_no_bool), Field(ge=0, le=_MAXIMO)]
Sala = Annotated[int, BeforeValidator(_no_bool), Field(ge=1, le=_MAXIMO)]


class Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Clase(Pedido):
    fila: Indice
    columna: Indice


class PedidoChoques(Pedido):
    clases: list[Clase] | None = None


class PedidoSugerencias(Pedido):
    paralelo: StrictStr
    bloqueDesde: Bloque  # noqa: N815 — nombre de la API
    reubicar: StrictBool = True
    profesorSupuesto: StrictStr | None = None  # noqa: N815


class PedidoAnalisis(Pedido):
    paralelo: StrictStr
    bloque: Bloque | None = None
    fila: Indice | None = None
    columna: Indice | None = None
    reubicar: StrictBool = True
    profesorSupuesto: StrictStr | None = None  # noqa: N815


class PedidoSimular(Pedido):
    paralelo: StrictStr
    bloqueDesde: Bloque  # noqa: N815
    columna: Indice | None = None
    destino: Bloque
    salaDestino: Sala | None = None  # noqa: N815
    forma: Literal["repartir", "afectados"] = "repartir"
    reubicar: StrictBool = True
    profesorSupuesto: StrictStr | None = None  # noqa: N815


def agregar(rutas: APIRouter, obtener: Callable[[str], Escenario]) -> None:
    """Agrega las consultas a ``rutas`` (``/escenarios``). ``obtener`` da el escenario o lanza su error."""

    def con_base(e: Escenario, datos: dict[str, Any]) -> dict[str, Any]:
        return {"escenarioId": e.id, "version": e.version, **datos}

    @rutas.get("/{id_escenario}/vigencia")
    def vigencia(id_escenario: str) -> dict[str, Any]:
        """¿La fotografía corresponde al horario, la predicción y la configuración de ahora?"""
        e = obtener(id_escenario)
        return con_base(e, e.vigencia)

    @rutas.post("/{id_escenario}/choques")
    def choques(id_escenario: str, pedido: PedidoChoques) -> dict[str, Any]:
        """Alumnos con choque y choques de malla de cada bloque, entre las clases elegidas."""
        e = obtener(id_escenario)
        clases = None if pedido.clases is None else [(c.fila, c.columna) for c in pedido.clases]
        return con_base(e, consultas.choques(e, clases))

    @rutas.get("/{id_escenario}/diagnosticos")
    def generales(id_escenario: str, carreras: Annotated[list[str] | None, Query()] = None) -> dict[str, Any]:
        """Los diagnósticos que no necesitan elegir nada. ``carreras`` filtra los choques de malla."""
        e = obtener(id_escenario)
        return con_base(e, diagnosticos.generales(e, carreras or []))

    @rutas.get("/{id_escenario}/diagnosticos/combinaciones")
    def combinaciones(id_escenario: str, asignaturas: Annotated[list[str], Query()]) -> dict[str, Any]:
        """¿Se pueden tomar juntas estas asignaturas?"""
        e = obtener(id_escenario)
        return con_base(e, diagnosticos.combinaciones(e, asignaturas))

    @rutas.get("/{id_escenario}/diagnosticos/malla")
    def malla(id_escenario: str, a: str, b: str) -> dict[str, Any]:
        """La explicación del choque de malla entre los paralelos ``a`` y ``b``."""
        e = obtener(id_escenario)
        return con_base(e, diagnosticos.malla(e, a, b))

    @rutas.get("/{id_escenario}/diagnosticos/reparto")
    def reparto(id_escenario: str, asignatura: str) -> dict[str, Any]:
        """Por qué los alumnos se reparten así entre los paralelos de la asignatura."""
        e = obtener(id_escenario)
        return con_base(e, diagnosticos.reparto(e, asignatura))

    @rutas.post("/{id_escenario}/sugerencias")
    def sugerencias(id_escenario: str, p: PedidoSugerencias) -> dict[str, Any]:
        """Los destinos posibles de la clase, del mejor al peor."""
        e = obtener(id_escenario)
        return con_base(e, consultas.sugerencias(e, p.paralelo, p.bloqueDesde, p.reubicar, p.profesorSupuesto))

    @rutas.post("/{id_escenario}/analisis")
    def analisis(id_escenario: str, p: PedidoAnalisis) -> dict[str, Any]:
        """Choques, profesores, horas, reparto y primeros destinos de una clase."""
        e = obtener(id_escenario)
        return con_base(e, consultas.analizar(e, p.paralelo, p.bloque, p.fila, p.columna, p.reubicar,
                                              p.profesorSupuesto))

    @rutas.post("/{id_escenario}/simular")
    def simular(id_escenario: str, p: PedidoSimular) -> dict[str, Any]:
        """Verifica un destino sin aplicarlo."""
        e = obtener(id_escenario)
        return con_base(e, consultas.simular(e, p.paralelo, p.bloqueDesde, p.columna, p.destino, p.salaDestino,
                                             p.forma, p.reubicar, p.profesorSupuesto))

    @rutas.get("/{id_escenario}/salas-libres")
    def salas_libres(id_escenario: str, bloque: Annotated[Bloque, Query()],
                     estudiantes: Annotated[Indice | None, Query()] = None,
                     columna: Annotated[Indice | None, Query()] = None) -> dict[str, Any]:
        """Las salas libres de un bloque, de la más justa a la más holgada."""
        e = obtener(id_escenario)
        return con_base(e, consultas.libres(e, bloque, estudiantes, columna))
