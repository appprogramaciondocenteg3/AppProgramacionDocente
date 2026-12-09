"""Restricción dura del profesor: que pueda venir y que no esté ya ocupado (R-PRO, R-MOV-06).

Las salas no son restricción para sugerir (se reasignan; ver ``salas.py``) y las ayudantías no atan
al profesor.
"""

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Final

from motor.dominio.catalogo import Catalogo, Entrada
from motor.dominio.modelo import DatosSemestre
from motor.dominio.normalizacion import asignatura_de_paralelo, colapsar_espacios, texto
from motor.dominio.semana import id_bloque

ACTIVIDADES_CON_PROFESOR: Final = frozenset({"CATEDRA", "TALLER", "LABORATORIO"})
_MARCAS_COMBINANTES: Final = re.compile("[\u0300-\u036f]")


@dataclass
class Recursos:
    disponibilidad: dict[int, set[str]] = field(default_factory=dict)  # bloque → siglas que pueden
    sigla_por_nombre: dict[str, str] = field(default_factory=dict)  # nombre comparable → sigla
    nombre_por_sigla: dict[str, str] = field(default_factory=dict)
    profesor_en_bloque: dict[tuple[int, str], list[str]] = field(default_factory=dict)  # (bloque, NOMBRE) → paralelos
    entradas_por_paralelo: dict[str, list[Entrada]] = field(default_factory=dict)
    con_taller: set[str] = field(default_factory=set)
    tiene_disponibilidad: bool = False


@dataclass(frozen=True)
class ProfesorDelParalelo:
    profesores: list[str]
    sin_profesor: bool  # alguna clase con profesor obligatorio tiene la celda vacía: no hay contra qué validar
    por_actividad: dict[str, list[str]]


def profesores_de_clase(celda: str, actividad: str, con_taller: bool) -> list[str]:
    """Profesores de una clase según su actividad (R-PRO-02). Las ayudantías no cuentan.

    En un paralelo con taller, «A, B» es A en cátedra (y laboratorio) y B en taller; con un solo
    nombre, es de todo. Sin taller, todos los nombres son de la cátedra.

    Origen: PF_Todo.gs › pfProfesoresDeClase_
    """
    if actividad not in ACTIVIDADES_CON_PROFESOR:
        return []
    t = texto(celda)
    if not t or t == "()":
        return []
    partes = [p for p in (texto(x) for x in t.split(",")) if p and p != "()"]
    if not partes or not con_taller:
        return partes
    if actividad == "TALLER":
        return [partes[1] if len(partes) > 1 else partes[0]]
    return [partes[0]]


def paralelos_con_taller(entradas: list[Entrada], horas_taller: Mapping[str, int]) -> set[str]:
    """Paralelos de asignaturas con taller: alguna clase de taller o horas de taller en MALLAS.

    Origen: PF_Todo.gs › pfParalelosConTaller_
    """
    asignaturas = {asignatura_de_paralelo(e.paralelo) for e in entradas if e.actividad == "TALLER" and not e.replica}
    return {e.paralelo for e in entradas
            if (a := asignatura_de_paralelo(e.paralelo)) in asignaturas or horas_taller.get(a, 0) > 0}


def nombre_comparable(nombre: str | None) -> str:
    """«María  GónzaléZ » → «MARIA GONZALEZ». Conserva la Ñ. Origen: PF_Todo.gs › pfNombreComparable_"""
    t = colapsar_espacios(texto(nombre).upper()).replace("Ñ", "\0")
    t = _MARCAS_COMBINANTES.sub("", unicodedata.normalize("NFD", t))
    return t.replace("\0", "Ñ")


def _iniciales(celda: str) -> list[str]:
    """Origen: PF_Todo.gs › pfSepararIniciales_"""
    return [v.upper() for v in (texto(x) for x in texto(celda).split(",")) if v]


def construir_recursos(datos: DatosSemestre, catalogo: Catalogo) -> Recursos:
    """Quién puede venir, quién ya está ocupado y las clases de cada paralelo.

    Origen: PF_Todo.gs › pfRecursos_ (con la disponibilidad y la tabla de siglas ya estructuradas)
    """
    rec = Recursos(tiene_disponibilidad=datos.disponibilidad is not None)
    for p in datos.profesores:
        sigla, nombre = texto(p.sigla).upper(), texto(p.nombre).upper()
        if sigla and nombre:
            rec.sigla_por_nombre[nombre_comparable(nombre)] = sigla
            rec.nombre_por_sigla[sigla] = nombre

    for bloque in sorted(datos.bloques, key=lambda b: b.fila_planilla):
        id_ = id_bloque(bloque.etiqueta)
        if id_ is None:
            continue
        siglas = rec.disponibilidad.setdefault(id_, set())
        for celda in (datos.disponibilidad or {}).get(bloque.etiqueta, ()):
            siglas.update(_iniciales(celda))

    rec.con_taller = paralelos_con_taller(catalogo.entradas, datos.horas_taller)
    for e in catalogo.entradas:
        rec.entradas_por_paralelo.setdefault(e.paralelo, []).append(e)
        if e.replica:
            continue
        for profesor in profesores_de_clase(e.profesor, e.actividad, e.paralelo in rec.con_taller):
            lista = rec.profesor_en_bloque.setdefault((e.bloque, profesor.upper()), [])
            if e.paralelo not in lista:
                lista.append(e.paralelo)
    return rec


def _profesores(rec: Recursos, e: Entrada) -> list[str]:
    return profesores_de_clase(e.profesor, e.actividad, e.paralelo in rec.con_taller)


def profesor_del_paralelo(rec: Recursos, paralelo: str) -> ProfesorDelParalelo:
    """Quién dicta el paralelo, según sus clases de cátedra, taller o laboratorio.

    Origen: PF_Todo.gs › pfProfesorDelParalelo_
    """
    profesores: list[str] = []
    por_actividad: dict[str, list[str]] = {}
    sin_profesor = con_actividad = False
    for e in rec.entradas_por_paralelo.get(paralelo, []):
        if e.actividad not in ACTIVIDADES_CON_PROFESOR or e.replica:
            continue
        con_actividad = True
        ps = _profesores(rec, e)
        if not ps:
            sin_profesor = True
            continue
        for p in ps:
            if p not in profesores:
                profesores.append(p)
            lista = por_actividad.setdefault(e.actividad, [])
            if p not in lista:
                lista.append(p)
    return ProfesorDelParalelo(profesores, con_actividad and sin_profesor, por_actividad)


def sigla_de_profesor(rec: Recursos, nombre: str) -> str:
    """Sigla de un profesor por su nombre, o el texto mismo si ya es una sigla. Origen: pfSiglaDeProfesor_"""
    n = texto(nombre).upper()
    return rec.sigla_por_nombre.get(nombre_comparable(n)) or (n if n in rec.nombre_por_sigla else "")


def puede_en_bloque(rec: Recursos, nombre: str, id_: int) -> bool | None:
    """Un profesor sin sigla puede siempre; ``None`` si no hay datos de disponibilidad. Origen: pfPuedeEnBloque_"""
    if not rec.tiene_disponibilidad:
        return None
    sigla = sigla_de_profesor(rec, nombre)
    return True if not sigla else sigla in rec.disponibilidad.get(id_, set())


def _otros_en(rec: Recursos, clave: tuple[int, str], paralelo: str) -> list[str]:
    """Origen: PF_Todo.gs › pfOtrosEn_"""
    otros: list[str] = []
    for p in rec.profesor_en_bloque.get(clave, []):
        if p != paralelo and p not in otros:
            otros.append(p)
    return otros


def conflictos(rec: Recursos, paralelo: str, desde: int, hasta: int, profesor_supuesto: str = "") -> list[str]:
    """Qué se rompe si la clase del paralelo en ``desde`` pasa a ``hasta`` (R-MOV-06). Vacío = nada.

    Son avisos, no bloqueos (supuesto de V-07 [PROP]).

    Origen: PF_Todo.gs › pfConflictos_
    """
    salida: list[str] = []
    for e in rec.entradas_por_paralelo.get(paralelo, []):
        if e.bloque != desde or e.replica or e.actividad not in ACTIVIDADES_CON_PROFESOR:
            continue
        de_clase = _profesores(rec, e)
        if not de_clase and profesor_supuesto:
            de_clase = profesores_de_clase(profesor_supuesto, e.actividad, paralelo in rec.con_taller)
        for profesor in de_clase:
            nombre = profesor.upper()
            sigla = sigla_de_profesor(rec, nombre)
            if rec.tiene_disponibilidad and sigla and sigla not in rec.disponibilidad.get(hasta, set()):
                m1 = f"{profesor} no está disponible en ese bloque"
                if m1 not in salida:
                    salida.append(m1)
            ocupado = _otros_en(rec, (hasta, nombre), paralelo)
            if ocupado:
                m2 = f"{profesor} ya hace clases ahí ({', '.join(ocupado)})"
                if m2 not in salida:
                    salida.append(m2)
    return salida


def lista_profesores(rec: Recursos) -> list[tuple[str, str]]:
    """(sigla, nombre) ordenados por nombre. Origen: PF_Todo.gs › pfListaProfesores_"""
    return sorted(rec.nombre_por_sigla.items(), key=lambda par: par[1])
