"""Datos que pidió la interfaz y que el motor no tenía (Sesión 13e, specs/consultas-interfaz).

Dos son portadas con paridad (``siglasPorTipo`` y ``tipoProfesor``, ``alumnosConClase`` sin la
caché ni la división por R); las demás son nuevas [PROP] y juntan funciones ya portadas:
el sobrecupo de cada clase, si unas asignaturas comparten carrera y los candidatos de R-ASG-02.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import normalizacion_de, texto
from motor.catalogo.grilla import fila_de
from motor.cambios.grilla import estudiantes_de_celda, fila_js
from motor.diagnosticos.comun import SIN_CARRERA, carreras_de, es_prestacion, info_salas, sobra, texto_paralelo
from motor.diagnosticos.horas import TIPOS_HORAS, horas_faltantes, paralelos_sin_clases, revisar_horas
from motor.formato import orden_utf16_js, texto_js
from motor.metricas import bloques_de_alumno
from motor.objeto_js import verdadero
from motor.recursos import nombre_comparable, separar_iniciales, sigla_de_profesor

_PLANTA = re.compile("PLANTA")
_AGREGADO = re.compile("AGREG")


# --- Salas ---


def clases_con_sobrecupo(grilla: Sequence[Any], catalogo: Mapping[str, Any],
                         salas_info: Mapping[int, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Las clases de ``sobrecupo_total``, una por una: ``[{paralelo, bloque, fila, columna, est,
    capacidad, faltan}]`` en el orden de ``catalogo.entradas`` (``fila`` y ``columna`` desde 0).
    ``faltan`` son los alumnos de más (matrícula); su suma es ``sobrecupo_total(...)["alumnos"]``."""
    salida = []
    for e in catalogo["entradas"]:
        if verdadero(e.get("replica")):
            continue
        est = estudiantes_de_celda(fila_js(grilla, e["fila"]), e["columna"])
        sb = sobra(salas_info, est, e["columna"])
        if verdadero(sb):
            salida.append({"paralelo": e["paralelo"], "bloque": e["bloque"], "fila": e["fila"],
                           "columna": e["columna"], "est": est,
                           "capacidad": salas_info[e["columna"]]["capacidad"], "faltan": sb})
    return salida


def hay_capacidades(grilla_cargada: Sequence[Any], catalogo: Mapping[str, Any]) -> bool:
    """¿Alguna sala trae su capacidad? Sin ninguna, las secciones de salas siempre dan 0."""
    return any(verdadero(s.get("capacidad")) for s in info_salas(grilla_cargada, catalogo).values())


# --- Profesores ---


def siglas_por_tipo(grilla: Sequence[Any]) -> dict[str, dict[str, bool]]:
    """Siglas de las columnas «Disponibilidad» (planta) y «Disponibilidad Agregados»:
    ``{planta: {sigla: True}, agregado: {sigla: True}}``.

    Origen: PF_App.html › siglasPorTipo (sin la caché)
    """
    enc = [texto(t).upper() for t in (fila_de(grilla, 1) or [])]
    c_p = enc.index("DISPONIBILIDAD") if "DISPONIBILIDAD" in enc else -1
    c_a = enc.index("DISPONIBILIDAD AGREGADOS") if "DISPONIBILIDAD AGREGADOS" in enc else -1
    out: dict[str, dict[str, bool]] = {"planta": {}, "agregado": {}}
    for f in range(2, len(grilla)):
        fila = fila_de(grilla, f) or []
        for c, tipo in ((c_p, "planta"), (c_a, "agregado")):
            if c >= 0:
                for s in separar_iniciales(fila[c] if c < len(fila) else None):
                    out[tipo][s.upper()] = True
    return out


def directorio_por_nombre(directorio: Sequence[Mapping[str, Any]] | None) -> dict[str, Mapping[str, Any]]:
    """``directorio()``: nombre comparable → fila de DIRECTORIO (la última gana).

    Origen: PF_App.html › directorio (sin la caché)
    """
    return {nombre_comparable(x.get("nombre")): x for x in directorio or []}


def tipo_profesor(nombre: object, directorio: Mapping[str, Mapping[str, Any]], recursos: Mapping[str, Any],
                  siglas: Mapping[str, Mapping[str, bool]]) -> str:
    """``"PLANTA"``, ``"AGREGADO"`` o ``""``: primero el TIPO de DIRECTORIO; si no, la columna de
    disponibilidad donde está su sigla. ``directorio``: el de ``directorio_por_nombre``;
    ``siglas``: el de ``siglas_por_tipo``.

    Origen: PF_App.html › tipoProfesor
    """
    t = (directorio.get(nombre_comparable(nombre)) or {}).get("tipo") or ""
    t = texto_js(t)
    if _PLANTA.search(t):
        return "PLANTA"
    if _AGREGADO.search(t):
        return "AGREGADO"
    s = (sigla_de_profesor(recursos, nombre) or "").upper()
    if s and siglas["agregado"].get(s):
        return "AGREGADO"
    if s and siglas["planta"].get(s):
        return "PLANTA"
    return ""


# --- Alumnos ---


def alumnos_con_clase(catalogo: Mapping[str, Any], indice: Mapping[str, Sequence[int]],
                      fotografia: Sequence[Sequence[str]], asignaturas: Sequence[str]) -> dict[str, Any]:
    """Alumnos de las asignaturas (los que llevan alguna, en cualquier paralelo) y, de ellos,
    cuántos ya tienen alguna clase, de cualquier asignatura, en cada bloque:
    ``{total, porBloque: {id: n}}`` en **alumnos simulados** (el original divide por R), con
    los bloques en orden. Una asignatura sin paralelos no suma.

    Origen: PF_App.html › alumnosConClase (sin la caché ni la división por R)
    """
    suyos: dict[int, bool] = {}
    for cur in asignaturas:
        for p in catalogo["cursoParalelos"].get(cur) or []:
            for a in indice.get(p) or []:
                suyos[a] = True
    por_bloque: dict[int, int] = {}
    for a in suyos:
        for b in dict.fromkeys(bloques_de_alumno(fotografia[a], catalogo["bloquesPorParalelo"])):
            por_bloque[b] = por_bloque.get(b, 0) + 1
    return {"total": len(suyos), "porBloque": dict(sorted(por_bloque.items()))}


# --- Asignaturas ---


def sin_carrera_comun(config: Mapping[str, Any] | None, asignaturas: Sequence[str]) -> bool:
    """¿Las asignaturas no comparten ninguna carrera? Las que no tienen carrera conocida no
    cuentan; si ninguna la tiene, falso (el original no avisa).

    Origen: PF_App.html › htmlCombinaciones (el aviso «Son de carreras distintas»)
    """
    comunes: list[Any] | None = None
    for a in asignaturas:
        cs = [c for c in carreras_de(config, a) if c != SIN_CARRERA]
        if not cs:
            continue
        comunes = cs if comunes is None else [c for c in comunes if c in cs]
    return comunes is not None and not comunes


def _candidato(config: Mapping[str, Any], catalogo: Mapping[str, Any], paralelo: str) -> dict[str, Any]:
    norm = normalizacion_de(catalogo)
    curso = norm.curso(paralelo)
    debe = ((config.get("horasMallas") or {}).get(curso))
    if not debe:
        mallas = "ausente"
    elif not any(verdadero(debe.get(t)) and debe.get(t) > 0 for t in TIPOS_HORAS):
        mallas = "cero"
    else:
        mallas = "presente"
    faltan = horas_faltantes(config, catalogo, paralelo)
    return {"paralelo": paralelo, "texto": texto_paralelo(paralelo, normalizacion=norm), "asignatura": curso,
            "faltan": faltan, "totalFaltante": sum(faltan.values()), "mallas": mallas}


def candidatos_agregar(config: Mapping[str, Any], catalogo: Mapping[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Los paralelos a los que se les puede agregar una clase (R-ASG-02):

    - ``sinHorario``: de CursosYProfes, del semestre, sin clases y propios; primero los que más horas
      les faltan, después por id (UTF-16).
    - ``faltanHoras``: con clases y menos horas que MALLAS, sin los de horas impares ni los de
      prestación, en el orden de ``revisar_horas``.
    - ``prestacionSinHorario``: como ``sinHorario``, de prestación, en orden de id.

    ``mallas`` dice si MALLAS trae sus horas (``"ausente"``, ``"cero"`` o ``"presente"``). Sin el
    filtro de carreras de la interfaz (``deLasCarreras``).

    Origen: PF_App.html › pintarLateral (las listas «Sin horario», «Les faltan horas» y
    «Prestación sin horario», l. 1089-1120)
    """
    norm = normalizacion_de(catalogo)
    sin_h = paralelos_sin_clases(config, catalogo)
    propios = [_candidato(config, catalogo, p) for p in sin_h if not es_prestacion(config, norm.curso(p))]
    propios.sort(key=lambda x: (-x["totalFaltante"], orden_utf16_js(x["paralelo"])))
    faltan = [_candidato(config, catalogo, x["paralelo"])
              for x in revisar_horas(catalogo, config.get("horasMallas") or {}, [])
              if not x["sinHorario"] and verdadero(x["faltan"]) and not x["impar"]
              and not es_prestacion(config, x["curso"])]
    servicio = [_candidato(config, catalogo, p) for p in sin_h if es_prestacion(config, norm.curso(p))]
    return {"sinHorario": propios, "faltanHoras": faltan, "prestacionSinHorario": servicio}


__all__ = ["alumnos_con_clase", "candidatos_agregar", "clases_con_sobrecupo", "directorio_por_nombre",
           "hay_capacidades", "siglas_por_tipo", "sin_carrera_comun", "tipo_profesor"]
