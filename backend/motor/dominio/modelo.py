"""Entidades de los datos de un semestre, ya estructurados (HANDOFF v2, «Entidades del dominio»).

El dominio no conoce la planilla ni el formato de archivo: los adaptadores de ``app/importacion``
entregan un ``DatosSemestre``. El orden de la planilla, que importa para la paridad (R-CAT-03),
llega explícito en ``Bloque.fila_planilla`` y ``Sala.columna_planilla`` [PROP].
"""

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Bloque:
    """Una fila de la grilla: un bloque de la semana (``Lu 1 - 2``)."""

    etiqueta: str
    fila_planilla: int
    protegido: bool = False  # clave protegida de la Escuela (R-MOV-04)


@dataclass(frozen=True)
class Sala:
    """Una sala: cinco columnas de la grilla (Curso, Actividad, Profesores, Sala, Est.)."""

    nombre: str
    columna_planilla: int
    capacidad: int | None = None  # None = desconocida
    genesis: bool = False
    tipo: str = ""
    replica_de: str | None = None  # R-CAT-04: la sala no existe, repite a otra


@dataclass(frozen=True)
class Clase:
    """Una celda Curso con su fila y su sala: un paralelo en un bloque y una sala."""

    paralelo: str  # texto como en la celda Curso; se normaliza con R-NOR-01
    bloque: str  # etiqueta de un Bloque
    sala: str  # nombre de una Sala
    actividad: str = ""
    profesores: str = ""  # convención «A, B» (R-PRO-02)
    pide_a3: bool = False  # la celda Sala pide la sala A3 (R-EDI-04)
    est: int | None = None  # Est.: alumnos estimados


@dataclass(frozen=True)
class Profesor:
    sigla: str
    nombre: str
    tipo: str = ""  # PLANTA o AGREGADO (R-PRO-06)


@dataclass(frozen=True)
class Asignatura:
    """Una fila de la lista de asignaturas del semestre (hoja ``Asignaturas<año>-<n>``)."""

    clave: str
    nombre: str = ""
    semestre: int | None = None
    tipo: str = ""
    carreras: str = ""  # «ICI, INF»


@dataclass(frozen=True)
class ParaleloCurso:
    """Una fila de la hoja de cursos (CursosYProfes): un paralelo que se dicta y quién lo dicta.

    En la planilla, la columna Profesores de la grilla lee este valor (CursosYProfes!H); por eso la
    importación lo copia en cada ``Clase`` del paralelo.
    """

    paralelo: str
    profesores: str = ""


@dataclass(frozen=True)
class DatosSemestre:
    """Todo lo que se importa de un semestre. Inmutable: mover una clase produce otro."""

    bloques: tuple[Bloque, ...]
    salas: tuple[Sala, ...]
    clases: tuple[Clase, ...]
    prediccion: tuple[str, ...]  # asignaturas de cada alumno simulado, en el orden de PREDICCION
    profesores: tuple[Profesor, ...] = ()
    # Bloque → siglas de quienes pueden venir. None = no hay datos de disponibilidad: no se revisa.
    disponibilidad: Mapping[str, tuple[str, ...]] | None = None
    horas_taller: Mapping[str, int] = field(default_factory=dict)  # asignatura → horas de taller
    # Listas del semestre (filtros de R-CAT-02). None = no se importó esa tabla: no se filtra.
    asignaturas: tuple[Asignatura, ...] | None = None
    paralelos: tuple[ParaleloCurso, ...] | None = None
