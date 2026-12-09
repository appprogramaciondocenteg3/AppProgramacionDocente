"""Catálogo: asignaturas, paralelos y bloques del horario (R-CAT-01 a R-CAT-04), y cursos por alumno.

El código antiguo recorre la grilla por filas y, dentro de cada fila, por columnas de sala. Aquí el
mismo recorrido sale del orden explícito: bloques por ``fila_planilla`` y salas por
``columna_planilla`` [PROP]. Ese orden fija el de ``paralelos`` y ``asignatura_paralelos``, que
afecta la fotografía (R-CAT-03).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field, replace

from motor.dominio.config import Config
from motor.dominio.modelo import DatosSemestre, Sala
from motor.dominio.normalizacion import (
    asignatura_de_paralelo,
    colapsar_espacios,
    normalizar_asignatura,
    normalizar_paralelo,
    texto,
)
from motor.dominio.semana import id_bloque


@dataclass(frozen=True)
class Entrada:
    """Una clase leída del horario."""

    paralelo: str
    bloque: int
    actividad: str  # en mayúsculas
    profesor: str  # texto de la celda Profesores
    sala: str  # texto de la celda Sala: el nombre de la sala, o «A3*» si pide la sala A3
    sala_columna: str  # nombre de la sala de la columna (en el código antiguo, la columna)
    replica: bool  # R-CAT-04: la misma clase anotada en una sala réplica


@dataclass(frozen=True)
class Excluida:
    """Clase que un filtro de R-CAT-02 dejó fuera: se informa, no se simula."""

    paralelo: str
    texto: str
    asignatura: str
    bloque: int
    sala: str
    motivo: str  # «asignatura» o «paralelo»


@dataclass
class Catalogo:
    asignaturas: list[str] = field(default_factory=list)
    paralelos: list[str] = field(default_factory=list)
    bloques_por_paralelo: dict[str, list[int]] = field(default_factory=dict)
    asignatura_paralelos: dict[str, list[str]] = field(default_factory=dict)
    entradas: list[Entrada] = field(default_factory=list)
    excluidas: list[Excluida] = field(default_factory=list)

    @property
    def conjunto_asignaturas(self) -> frozenset[str]:
        return frozenset(self.asignaturas)


def _nombre_comparable(nombre: str | None) -> str:
    """Nombres de sala sin importar mayúsculas ni espacios (pfColumnasReplica_)."""
    return colapsar_espacios(texto(nombre).upper())


def salas_reales(salas: Sequence[Sala]) -> dict[str, str]:
    """Sala réplica → su sala real, solo si las dos existen.

    Origen: PF_Todo.gs › pfColumnasReplica_ (por nombre de sala en vez de por columna)
    """
    por_nombre = {_nombre_comparable(s.nombre): s.nombre for s in salas}
    reales: dict[str, str] = {}
    for s in salas:
        if s.replica_de is None:
            continue
        real = por_nombre.get(_nombre_comparable(s.replica_de))
        if real is not None:
            reales[s.nombre] = real
    return reales


def construir_catalogo(datos: DatosSemestre, config: Config) -> Catalogo:
    """Lee las clases en el orden de la planilla y arma el catálogo.

    Origen: PF_Todo.gs › pfConstruirCatalogo_
    """
    cat = Catalogo()
    bloques_de: dict[str, set[int]] = {}
    salas = sorted(datos.salas, key=lambda s: s.columna_planilla)
    reales = salas_reales(salas)
    permitidas = set(config.asignaturas_semestre) if config.asignaturas_semestre else None
    paralelos_ok = (set(config.paralelos_cursos)
                    if config.exigir_paralelo_en_cursos and config.paralelos_cursos else None)

    celdas = {(c.bloque, c.sala): c for c in datos.clases}
    vistas: set[str] = set()
    for bloque in sorted(datos.bloques, key=lambda b: b.fila_planilla):
        id_ = id_bloque(bloque.etiqueta)
        if id_ is None:
            continue
        for sala in salas:
            clase = celdas.get((bloque.etiqueta, sala.nombre))
            if clase is None:
                continue
            paralelo = normalizar_paralelo(clase.paralelo)
            if not paralelo:
                continue
            asignatura = asignatura_de_paralelo(paralelo)
            if not asignatura:
                continue
            motivo = ("asignatura" if permitidas is not None and asignatura not in permitidas
                      else "paralelo" if paralelos_ok is not None and paralelo not in paralelos_ok else None)
            if motivo:
                cat.excluidas.append(Excluida(paralelo, texto(clase.paralelo), asignatura, id_, sala.nombre, motivo))
                continue

            if asignatura not in vistas:
                vistas.add(asignatura)
                cat.asignaturas.append(asignatura)
            if paralelo not in bloques_de:
                bloques_de[paralelo] = set()
                cat.paralelos.append(paralelo)
                cat.asignatura_paralelos.setdefault(asignatura, []).append(paralelo)
            bloques_de[paralelo].add(id_)
            real = reales.get(sala.nombre)
            clase_real = celdas.get((bloque.etiqueta, real)) if real is not None else None
            cat.entradas.append(Entrada(
                paralelo=paralelo,
                bloque=id_,
                actividad=texto(clase.actividad).upper(),
                profesor=texto(clase.profesores),
                sala="A3*" if clase.pide_a3 else sala.nombre,
                sala_columna=sala.nombre,
                replica=clase_real is not None and normalizar_paralelo(clase_real.paralelo) == paralelo,
            ))

    cat.bloques_por_paralelo = {p: sorted(bloques_de[p]) for p in cat.paralelos}
    return cat


def cursos_por_alumno(prediccion: Sequence[str], catalogo: Catalogo, config: Config) -> list[list[str]]:
    """Asignaturas de cada alumno, normalizadas (R-NOR-02), sin repetir y solo si están en el catálogo.

    Origen: PF_Todo.gs › pfCursosPorAlumno_
    """
    conjunto = catalogo.conjunto_asignaturas
    salida: list[list[str]] = []
    for fila in prediccion:
        vistos: set[str] = set()
        cursos: list[str] = []
        for materia in texto(fila).split(","):
            curso = normalizar_asignatura(materia, conjunto, config.corregir_siglas_con_guion)
            if curso and curso in conjunto and curso not in vistos:
                vistos.add(curso)
                cursos.append(curso)
        salida.append(cursos)
    return salida


def listas_del_semestre(claves: Sequence[str] | None,
                        paralelos: Sequence[str] | None) -> tuple[tuple[str, ...] | None, tuple[str, ...] | None]:
    """Los dos filtros de R-CAT-02 a partir de las listas importadas.

    - Asignaturas: claves sin espacios en los extremos y sin repetir. Se suman las asignaturas de
      la hoja de cursos que no están en la lista (cursos para otras escuelas), y todo se ordena.
    - Paralelos: normalizados (R-NOR-01), sin repetir y ordenados.

    Una lista vacía o que no se importó (``None``) no filtra.

    Origen: PF_Todo.gs › pfLeerAsignaturasSemestre_, pfSumarCursosFueraDeLista_, pfLeerParalelosCursos_
    y pfLeerConfig_ (la parte que no lee la planilla)
    """
    asignaturas: list[str] | None = None
    if claves is not None:
        asignaturas = list(dict.fromkeys(k for k in (texto(c) for c in claves) if k))
        for p in paralelos or []:
            id_ = normalizar_paralelo(p)
            k = asignatura_de_paralelo(id_) if id_ else ""
            if k and k not in asignaturas:
                asignaturas.append(k)
        asignaturas.sort()
    lista_paralelos = sorted(dict.fromkeys(i for i in (normalizar_paralelo(p) for p in paralelos or []) if i))
    return (tuple(asignaturas) if asignaturas else None,
            tuple(lista_paralelos) if lista_paralelos else None)


def config_con_listas(datos: DatosSemestre, config: Config) -> Config:
    """La configuración con los filtros de R-CAT-02 que traen los datos importados."""
    if datos.asignaturas is None and datos.paralelos is None:
        return config
    asignaturas, paralelos = listas_del_semestre(
        None if datos.asignaturas is None else [a.clave for a in datos.asignaturas],
        None if datos.paralelos is None else [p.paralelo for p in datos.paralelos])
    return replace(config, asignaturas_semestre=asignaturas, paralelos_cursos=paralelos)
