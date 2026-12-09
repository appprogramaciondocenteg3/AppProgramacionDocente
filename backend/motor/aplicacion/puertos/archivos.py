"""Puertos de importación y exportación. Solo los adaptadores de ``app/`` conocen el formato de archivo.

El formato es provisional [PROP] hasta V-02 y V-03 (``specs/importacion/SPEC.md``).
"""

from dataclasses import dataclass, field
from typing import Literal, Protocol

from motor.dominio.modelo import DatosSemestre

# bloquea: no se crea el escenario · rechaza fila: esa fila no se importa · aviso: se importa igual
Gravedad = Literal["bloquea", "rechaza fila", "aviso"]


@dataclass(frozen=True)
class Problema:
    """Una fila del informe de importación."""

    archivo: str
    fila: int | None  # número de fila en el archivo (1 = encabezado); None si es del archivo entero
    columna: str | None
    motivo: str
    gravedad: Gravedad


@dataclass(frozen=True)
class LecturaSemestre:
    """Lo que entrega una fuente: los datos (si se pudieron leer) y el informe por fila."""

    datos: DatosSemestre | None
    informe: list[Problema] = field(default_factory=list)

    @property
    def bloquea(self) -> bool:
        return self.datos is None or any(p.gravedad == "bloquea" for p in self.informe)


class FuenteDatosSemestre(Protocol):
    """Una importación concreta (los archivos ya recibidos), lista para leerse."""

    def leer(self) -> LecturaSemestre: ...


class FormatoExportacion(Protocol):
    """Escribe el horario en un formato de archivo."""

    extension: str
    tipo_mime: str

    def escribir(self, datos: DatosSemestre) -> bytes: ...
