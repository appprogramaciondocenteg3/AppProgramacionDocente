"""Salas libres de un bloque para recibir una clase (R-MOV-07)."""

import math
from dataclasses import dataclass
from functools import cmp_to_key

from motor.dominio.catalogo import salas_reales
from motor.dominio.modelo import DatosSemestre
from motor.dominio.normalizacion import texto
from motor.dominio.semana import id_bloque


@dataclass(frozen=True)
class SalaLibre:
    nombre: str
    columna: int  # columna_planilla de la sala
    capacidad: int | None
    genesis: bool
    misma: bool  # es la sala donde está hoy la clase
    cabe: bool  # sin capacidad o sin estimación conocidas, siempre cabe (B-09)


def etiqueta_de_id(datos: DatosSemestre, id_: int) -> str | None:
    """La etiqueta del primer bloque (en el orden de la planilla) con ese id. Origen: pfFilaDeBloque_"""
    for b in sorted(datos.bloques, key=lambda b: b.fila_planilla):
        if id_bloque(b.etiqueta) == id_:
            return b.etiqueta
    return None


def _comparar(a: SalaLibre, b: SalaLibre) -> int:
    if a.misma != b.misma:
        return -1 if a.misma else 1
    if a.cabe != b.cabe:
        return -1 if a.cabe else 1
    ca = math.inf if a.capacidad is None else a.capacidad
    cb = math.inf if b.capacidad is None else b.capacidad
    if ca == cb:
        return 0  # en JS, Infinity − Infinity es NaN, que el orden toma como empate
    diferencia = ca - cb if a.cabe else cb - ca
    return -1 if diferencia < 0 else 1


def salas_libres(datos: DatosSemestre, id_destino: int, sala_origen: str | None,
                 estudiantes: int | None) -> list[SalaLibre]:
    """La que ya usa primero, luego las que alcanzan de la más justa a la más holgada, y al final
    las que no alcanzan de la más grande a la más chica. Las salas réplica no se ofrecen.

    Origen: PF_Todo.gs › pfSalasLibres_
    """
    etiqueta = etiqueta_de_id(datos, id_destino)
    ocupadas = {c.sala for c in datos.clases if c.bloque == etiqueta and texto(c.paralelo)}
    replicas = salas_reales(datos.salas)
    libres = [
        SalaLibre(
            nombre=s.nombre,
            columna=s.columna_planilla,
            capacidad=s.capacidad,
            genesis=s.genesis,
            misma=s.nombre == sala_origen,
            cabe=estudiantes is None or s.capacidad is None or s.capacidad >= estudiantes,
        )
        for s in sorted(datos.salas, key=lambda s: s.columna_planilla)
        if etiqueta is not None and s.nombre not in ocupadas and s.nombre not in replicas
    ]
    return sorted(libres, key=cmp_to_key(_comparar))
