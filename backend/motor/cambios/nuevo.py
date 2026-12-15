"""Cambios, paralelo nuevo: siguiente número, propuesta de salas y paralelos sin horario (R-ASG-05).

Funciones puras de PF_Nuevo (PF_Todo.gs). Crear el paralelo en CursosYProfes
(``pfCrearParalelo``) es de la planilla y no se migra. Ver specs/cambios/SPEC.md.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from motor.cambios.grilla import entero_js, estudiantes_de_celda, salas_libres
from motor.catalogo import normalizacion_de, salas, texto
from motor.catalogo.grilla import Grilla
from motor.constantes import etiqueta_bloque
from motor.formato import cortar_js, numero_js
from motor.movimientos.analisis import NOMBRE_ACTIVIDAD
from motor.movimientos.estado import sin_prototipo
from motor.objeto_js import igual_estricto, indice_js, leer, ordenar_v8, verdadero


def _numero_final(paralelo: str) -> float:
    """``Number(p.slice(-2))``."""
    return numero_js(cortar_js(paralelo, -2))


def siguiente_numero(clave: str, numeros_en_cursos: Sequence[Any], catalogo: Mapping[str, Any]) -> int | float:
    """Uno más que el mayor número de paralelo de la asignatura: en la hoja de cursos
    (``numeros_en_cursos``), en el catálogo (los 2 últimos caracteres) y en las excluidas.

    Origen: PF_Todo.gs › pfSiguienteNumero_
    """
    mayor: float = 0
    for x in numeros_en_cursos:
        n = numero_js(x)
        if math.isfinite(n) and n > mayor:
            mayor = n
    curso_paralelos = catalogo.get("cursoParalelos") or {}
    sin_prototipo(curso_paralelos, clave, "asignatura")
    for p in curso_paralelos.get(clave) or []:
        m = _numero_final(p)
        if math.isfinite(m) and m > mayor:
            mayor = m
    for e in catalogo.get("excluidas") or []:
        if not igual_estricto(e["curso"], clave):
            continue
        m = _numero_final(e["paralelo"])
        if math.isfinite(m) and m > mayor:
            mayor = m
    return entero_js(mayor + 1)  # type: ignore[return-value]


def _comparar_entradas(a: Mapping[str, Any], b: Mapping[str, Any]) -> float:
    d = a["bloque"] - b["bloque"]
    return d if verdadero(d) else a["columna"] - b["columna"]


def propuesta_nuevo(datos: Grilla, catalogo: Mapping[str, Any], paralelo: str) -> list[dict[str, Any]]:
    """Para cada clase del paralelo original (sin réplicas, por bloque y columna): sus salas
    libres en ese bloque y una sugerida, sin repetir sala dentro del bloque (un laboratorio en
    dos salas pide dos).

    Origen: PF_Todo.gs › pfPropuestaNuevo_
    """
    entradas = [e for e in catalogo["entradas"] if igual_estricto(e["paralelo"], paralelo) and not verdadero(e["replica"])]
    numericos = all(isinstance(e["bloque"], int) and isinstance(e["columna"], int) for e in entradas)
    entradas = ordenar_v8(entradas, _comparar_entradas, total=numericos)
    nombre = {s["columna"]: s["nombre"] for s in salas(datos, catalogo["columnasDeSala"])}
    usadas: dict[Any, dict[int, bool]] = {}
    salida = []
    for k, e in enumerate(entradas):
        est = estudiantes_de_celda(datos[e["fila"]], e["columna"])
        libres = salas_libres(datos, e["fila"], -1, est)
        u = usadas.setdefault(e["bloque"], {})
        sugerida = next((s for s in libres if not u.get(s["columna"])), None)
        if sugerida:
            u[sugerida["columna"]] = True
        sin_prototipo(NOMBRE_ACTIVIDAD, e["actividad"], "actividad")
        sala_origen = nombre.get(e["columna"])
        salida.append({
            "k": k, "idBloque": e["bloque"], "bloque": etiqueta_bloque(e["bloque"]),
            "actividad": e["actividad"], "nombreActividad": leer(NOMBRE_ACTIVIDAD, e["actividad"]) or e["actividad"],
            "salaOrigen": sala_origen if verdadero(sala_origen) else e["sala"], "estudiantes": est,
            "opciones": libres, "sugerida": sugerida["columna"] if sugerida else None,
            "origen": {"fila": e["fila"] + 1, "columna": e["columna"] + 1},
        })
    return salida


def paralelos_sin_horario(valores_d: Sequence[Any], clave: str, catalogo: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Paralelos de la asignatura ``clave`` que están en la hoja de cursos (columna D, una
    lista por fila) pero no tienen clases ni están excluidos: ``[{texto, numero}]`` ordenados
    por ``numero`` (``Number(id.slice(-2)) || id.slice(-2)``).

    Origen: PF_Todo.gs › pfParalelosSinHorario_
    """
    salida: list[dict[str, Any]] = []
    vistos: set[str] = set()
    bpp = catalogo["bloquesPorParalelo"]
    excluidas = catalogo.get("excluidas") or []
    norm = normalizacion_de(catalogo)  # el modo con que se armó el catálogo (Sesión RC1b)
    for fila in valores_d:
        t = texto(indice_js(fila, 0))
        pid = norm.paralelo_comparable(t)
        if not pid or not igual_estricto(norm.curso(pid), clave) or pid in vistos:
            continue
        vistos.add(pid)
        if pid in bpp:
            continue
        if any(igual_estricto(e["paralelo"], pid) for e in excluidas):
            continue
        final = cortar_js(pid, -2)
        n = numero_js(final)
        salida.append({"texto": t, "numero": entero_js(n) if verdadero(n) else final})
    numeros = [numero_js(s["numero"]) for s in salida]
    total = not any(math.isnan(x) for x in numeros)
    return ordenar_v8(salida, lambda a, b: _resta(numero_js(a["numero"]), numero_js(b["numero"])), total=total)


def _resta(a: float, b: float) -> float:
    r = a - b
    return 0 if math.isnan(r) else r


__all__ = ["paralelos_sin_horario", "propuesta_nuevo", "siguiente_numero"]
