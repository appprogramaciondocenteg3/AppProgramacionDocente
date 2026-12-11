"""Apoyo de las pruebas de diagnósticos (Sesión 12): grillas inventadas con todo lo que
miran los diagnósticos, y el mismo escenario en Python y en Node.

Sobre ``grilla_inventada`` (datos inventados: siglas ``Z…``, profesores ANA…FELI) se
cambian las salas (IBC, SIB, Génesis, dos PISCIS del pool sin capacidad), los alumnos de
cada clase (para el sobrecupo), se marcan clases A3 (a veces dos en un bloque) y se
agregan celdas fuera de la planilla: «RESERVADO …», «PEDIDA SALA», un optativo ``OII``,
un servicio ``-XX`` y un paralelo que no está en CursosYProfes. La configuración trae
semestres (a veces uno que no es número), carreras, tipos, nombres, audiencias, horas de
MALLAS y CursosYProfes (con paralelos sin clases).
"""

from __future__ import annotations

import copy
import math
from typing import Any

from apoyo import a_js
from apoyo_movimientos import grilla_inventada
from motor.azar import mulberry32
from motor.catalogo import construir_catalogo, curso_desde_paralelo, normalizar_paralelo
from motor.config import config_por_defecto
from motor.fotografia import construir_fotografia, cursos_por_alumno
from motor.movimientos import contexto
from motor.recursos import construir_recursos

SALAS = [("IBC 2-1", 30, ""), ("SIB 3", 45, ""), ("PISCIS", None, "pool"), ("IBC 2-2", 25, "GENESIS"),
         ("PISCIS", None, "pool"), ("SIB 4", 60, "GENESIS")]
CARRERAS = ["ICI", "ICD", "INF", "ICI_"]


def grilla_diagnosticos(semilla: int, salas: int = 6, asignaturas: int = 10,
                        alumnos: int = 80) -> tuple[list[list[Any]], list[list[Any]], dict[str, Any]]:
    """``(horario, prediccion, extra)``: ``extra`` se suma a ``config_por_defecto()``."""
    h, pred = grilla_inventada(semilla, salas=salas, asignaturas=asignaturas, alumnos=alumnos)
    rnd = mulberry32(semilla * 7919 + 1)
    entero = lambda a, b: a + math.floor(rnd() * (b - a + 1))  # noqa: E731
    for s in range(salas):
        c = 3 + 5 * s
        nombre, capacidad, marca = SALAS[s % len(SALAS)]
        h[0][c] = nombre
        h[0][c + 1] = f"capac: {capacidad}" if capacidad else ""
        h[0][c + 2] = "GENESIS" if marca == "GENESIS" else ""
        if marca == "pool":
            h[1][c + 3] = "Tipo Sala"
    filas_bloque = range(2, len(h))
    # Alumnos por clase y marcas A3.
    for f in filas_bloque:
        for s in range(salas):
            c = 3 + 5 * s
            if h[f][c]:
                h[f][c + 4] = entero(5, 70)
                if rnd() < 0.12:
                    h[f][c + 3] = "A3*"
    # Dos A3 en un mismo bloque.
    for f in filas_bloque:
        ocupadas = [3 + 5 * s for s in range(salas) if h[f][3 + 5 * s]]
        if len(ocupadas) >= 2:
            for c in ocupadas[:2]:
                h[f][c + 3] = "A3*"
            break
    nombres = sorted({curso_desde_paralelo(normalizar_paralelo(h[f][3 + 5 * s]))
                      for f in filas_bloque for s in range(salas) if h[f][3 + 5 * s]})
    # Fuera de la planilla, en celdas vacías.
    vacias = [(f, 3 + 5 * s) for f in filas_bloque for s in range(salas) if not h[f][3 + 5 * s]]
    extras = ["RESERVADO DECANATO", "reservado ICI", "PEDIDA SALA", "OII1234-1", "ZQQ9999-XX", nombres[0] + "-9",
              "RESERVADO DECANATO"]
    for texto_celda in extras:
        if not vacias:
            break
        f, c = vacias.pop(entero(0, len(vacias) - 1))
        h[f][c:c + 5] = [texto_celda, "CATEDRA", "ANA", "", 10]
    semestres = {}
    for i, a in enumerate(nombres + ["OII1234", "ZQQ9999"]):
        semestres[a] = "Electivo" if i == 3 and semilla % 2 else str(entero(1, 3))
    carreras = {a: [CARRERAS[k] for k in range(len(CARRERAS)) if rnd() < 0.5] for a in nombres}
    tipos = {a: ["NORMAL", "PRESTACION", "OTRAS ESCUELAS", "OPTATIVO"][entero(0, 3)] for a in nombres}
    horas = {a: {"CATEDRA": 2 * entero(1, 2), "AYUDANTIA": 2 * entero(0, 1), "TALLER": entero(0, 2),
                 "LABORATORIO": 2 * entero(0, 1)} for a in nombres if rnd() < 0.85}
    paralelos = sorted({normalizar_paralelo(h[f][3 + 5 * s]) for f in filas_bloque for s in range(salas)
                        if h[f][3 + 5 * s] and h[f][3 + 5 * s] not in extras})
    cursos = paralelos + [nombres[1] + "-07", nombres[2] + "-08", "ZXT9000-XX", "ZNO0000-01"]
    extra = {
        "asignaturasSemestre": nombres + ["OII1234"],
        "exigirParaleloEnCursos": True,
        "paralelosCursos": cursos,
        "semestresAsignaturas": semestres,
        "carrerasAsignaturas": carreras,
        "tiposAsignaturas": tipos,
        "nombresAsignaturas": {a: "Asignatura " + a for a in nombres},
        "audienciasAsignaturas": {a: ["ICD", "ICI_"] for a in nombres[::3]},
        "horasMallas": horas,
        "hojaAsignaturasUsada": "Asignaturas 2027-1",
        "ventanaIdeal": 4,
        "semilla": semilla,
    }
    if semilla % 3 == 0 and salas >= 6:  # SIB 4 (columna 28) es la réplica de IBC 2-1 (columna 3)
        extra["salasReplica"] = {"SIB 4": "IBC 2-1"}
        for f in filas_bloque:
            if h[f][3] and h[f][3] not in extras and not h[f][28] and rnd() < 0.6:
                h[f][28:33] = h[f][3:8]
    return h, pred, extra


def grilla_modificada(h: list[list[Any]], semilla: int) -> list[list[Any]]:
    """Una copia con algunas celdas Curso/Actividad cambiadas y marcas A3 puestas o quitadas."""
    g = copy.deepcopy(h)
    rnd = mulberry32(semilla + 17)
    for f in range(2, len(g)):
        for c in range(3, len(g[f]) - 5, 5):
            r = rnd()
            if g[f][c] and r < 0.1:
                g[f][c + 3] = "" if g[f][c + 3] == "A3*" else "A3*"
            elif g[f][c] and r < 0.15:
                g[f][c + 1] = "TALLER"
            elif not g[f][c] and r < 0.04:
                g[f][c] = "ZNU0001-1"
    return g


def escenario_diag_py(h: list[list[Any]], pred: list[list[Any]], extra: dict[str, Any]) -> dict[str, Any]:
    cfg = config_por_defecto()
    cfg.update(extra)
    cat = construir_catalogo(h, cfg)
    foto = construir_fotografia(cursos_por_alumno(pred, cat, cfg), cat, cfg)["fotografia"]
    rec = construir_recursos(h, cat, cfg.get("horasMallas"))
    return {"cfg": cfg, "cat": cat, "foto": foto, "rec": rec, "ctx": contexto(cat, foto, cfg, rec)}


def escenario_diag_js(h: list[list[Any]], pred: list[list[Any]], extra: dict[str, Any]) -> str:
    """Define en el contexto del navegador ``cfg``, ``grilla``, ``catalogo``, ``recursos``,
    ``ctx`` (con ``fotografia``, ``indice`` y ``replicas`` por fijar) y ``salasInfo``."""
    return (f"var H = {a_js(h)}, P = {a_js(pred)}; cfg = m.pfConfigPorDefecto(); "
            f"Object.assign(cfg, {a_js(extra)}); grilla = H; catalogo = m.pfConstruirCatalogo_(H, cfg); "
            "var foto = m.pfConstruirFotografia_(m.pfCursosPorAlumno_(P, catalogo, cfg), catalogo, cfg).fotografia; "
            "recursos = m.pfRecursos_(H, catalogo, cfg.horasMallas); "
            "ctx = m.pfContexto_(catalogo, foto, cfg, recursos); armarSalas();")


__all__ = ["escenario_diag_js", "escenario_diag_py", "grilla_diagnosticos", "grilla_modificada"]
