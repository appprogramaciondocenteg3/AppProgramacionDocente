"""Apoyo de las pruebas de movimientos: grillas inventadas y el mismo escenario en Python y en Node.

Todos los datos son inventados (siglas ``Z…``, profesores ANA…FELI, salas S1…). La grilla
tiene la forma de la antigua (como ``fixtures/escenario-b/horario.json``): dos filas de
encabezado, una fila por bloque (Lu 1-2 … Vi 13-14), cinco columnas por sala y, al final,
la disponibilidad por bloque y la tabla sigla/profesor.
"""

from __future__ import annotations

import json
import math
from typing import Any

from apoyo import FIXTURES, a_js
from motor.azar import mulberry32
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.constantes import BLOQUES_TEXTO, DIAS_TEXTO, TOTAL_BLOQUES
from motor.fotografia import construir_fotografia, cursos_por_alumno
from motor.metricas import estado_desde_fotografia
from motor.movimientos import contexto
from motor.recursos import construir_recursos

PROFESORES = [("A", "ANA"), ("B", "BETO"), ("C", "CARLA"), ("D", "DANI"), ("E", "EVA")]
SIN_SIGLA = "FELI"  # profesor sin sigla: disponible en todos los bloques
ACTIVIDADES = ["CATEDRA", "CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"]


def grilla_inventada(semilla: int, salas: int = 4, asignaturas: int = 8, alumnos: int = 60,
                     externo: bool = True) -> tuple[list[list[Any]], list[list[Any]]]:
    """``(horario, prediccion)`` inventados con ``mulberry32(semilla)``.

    Asignaturas con 1 a 3 paralelos de 1 a 3 bloques (cátedra, ayudantía, taller o
    laboratorio, a veces en dos salas del mismo bloque), un paralelo externo ``-XX`` si
    ``externo`` y alumnos con 1 a 5 asignaturas (a veces una que no está en la grilla).
    """
    rnd = mulberry32(semilla)
    entero = lambda a, b: a + math.floor(rnd() * (b - a + 1))  # noqa: E731
    ancho = 3 + 5 * salas
    fila0 = ["", "", ""] + sum(([f"S{s + 1}", f"capac: {entero(15, 60)}", "", "", ""] for s in range(salas)), [])
    fila1 = ["", "", "Bloque"] + ["Curso", "Actividad", "Profesores", "Sala", "Est"] * salas
    fila0 += ["", "", "", "", ""]
    fila1 += ["Disponibilidad", "Disponibilidad Agregados", "", "sigla", "profesor"]
    filas = [fila0, fila1]
    for b in range(TOTAL_BLOQUES):
        f = [DIAS_TEXTO[b // 7] + " " + BLOQUES_TEXTO[b % 7], "", BLOQUES_TEXTO[b % 7]] + [""] * (5 * salas)
        disp = [s for s, _ in PROFESORES if rnd() < 0.75]
        f += [", ".join(disp), "", ""]
        f += list(PROFESORES[b]) if b < len(PROFESORES) else ["", ""]
        filas.append(f)
    libres = [(b, s) for b in range(TOTAL_BLOQUES) for s in range(salas)]

    def poner(paralelo_hoja: str, actividad: str, profesor: str, b: int, s: int) -> None:
        c = 3 + 5 * s
        filas[2 + b][c:c + 5] = [paralelo_hoja, actividad, profesor, f"S{s + 1}", 20]

    nombres = [f"Z{chr(65 + i % 26)}{chr(65 + (i * 7) % 26)}{1000 + i}" for i in range(asignaturas)]
    todos_prof = [n for _, n in PROFESORES] + [SIN_SIGLA, "ANA, BETO", "()"]
    for a in nombres:
        for j in range(entero(1, 3)):
            hoja = f"{a}-{j + 1}"
            for k in range(entero(1, 3)):
                if not libres:
                    break
                b, s = libres.pop(entero(0, len(libres) - 1))
                act = ACTIVIDADES[0] if k == 0 else ACTIVIDADES[entero(0, len(ACTIVIDADES) - 1)]
                prof = todos_prof[entero(0, len(todos_prof) - 1)]
                poner(hoja, act, prof, b, s)
                otra = [x for x in libres if x[0] == b]
                if act == "LABORATORIO" and otra and rnd() < 0.5:  # laboratorio dividido
                    libres.remove(otra[0])
                    poner(hoja, act, prof, b, otra[0][1])
    if externo and libres:
        b, s = libres.pop(entero(0, len(libres) - 1))
        poner("ZXT9000-XX", "CATEDRA", "ANA", b, s)
        nombres.append("ZXT9000")
    pred: list[list[Any]] = [["alumno", "asignaturas"]]
    for i in range(alumnos):
        lista = sorted({nombres[entero(0, len(nombres) - 1)] for _ in range(entero(1, 5))})
        if rnd() < 0.05:
            lista.append("ZNO0000")
        pred.append([i + 1, ", ".join(lista)])
    for f in filas:
        assert len(f) == ancho + 5
    return filas, pred


def escenario_b() -> tuple[list[list[Any]], list[list[Any]], dict[str, Any]]:
    base = FIXTURES / "escenario-b"
    leer = lambda n: json.loads((base / n).read_text(encoding="utf-8"))  # noqa: E731
    param = leer("config.json")
    return leer("horario.json"), leer("prediccion.json"), {"semilla": param["semilla"],
                                                          "ventanaIdeal": param["ventanaIdeal"]}


def escenario_py(horario: list[list[Any]], prediccion: list[list[Any]], extra: dict[str, Any]) -> dict[str, Any]:
    """Catálogo → fotografía → estado → recursos → contexto, en Python."""
    cfg = config_por_defecto()
    cfg.update(extra)
    cat = construir_catalogo(horario, cfg)
    foto = construir_fotografia(cursos_por_alumno(prediccion, cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    rec = construir_recursos(horario, cat)
    return {"cfg": cfg, "cat": cat, "foto": foto, "est": est, "rec": rec, "ctx": contexto(cat, foto, cfg, rec)}


def escenario_js(horario: list[list[Any]], prediccion: list[list[Any]], extra: dict[str, Any]) -> str:
    """Lo mismo en JS: define ``cfg``, ``cat``, ``foto``, ``est``, ``rec`` y ``ctx``."""
    return (f"var H = {a_js(horario)}, P = {a_js(prediccion)}; var cfg = m.pfConfigPorDefecto(); "
            f"Object.assign(cfg, {a_js(extra)}); var cat = m.pfConstruirCatalogo_(H, cfg); "
            "var foto = m.pfConstruirFotografia_(m.pfCursosPorAlumno_(P, cat, cfg), cat, cfg).fotografia; "
            "var est = m.pfEstadoDesdeFotografia_(foto, cat.bloquesPorParalelo, cfg.ventanaIdeal); "
            "var rec = m.pfRecursos_(H, cat); var ctx = m.pfContexto_(cat, foto, cfg, rec);")


__all__ = ["escenario_b", "escenario_js", "escenario_py", "grilla_inventada"]
