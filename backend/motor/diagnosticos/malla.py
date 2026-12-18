"""Choques de malla (R-DIA-02, glosario de HANDOFF §3).

En un bloque, clases de asignaturas distintas del mismo semestre de malla y con una
carrera en común. No depende de los alumnos: es curricular. No es el «choque» de
``metricas``/``resumen``, que cuenta alumnos de la fotografía con dos clases en el mismo
bloque (specs/diagnosticos-exportar/SPEC.md, rarezas).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import normalizacion_de
from motor.diagnosticos.combinaciones import combinaciones
from motor.diagnosticos.comun import SIN_CARRERA, carreras_de, semestre_de
from motor.formato import fmt, numero_js, orden_utf16_js
from motor.metricas import VENTANAS_ANTIGUO
from motor.movimientos.estado import sin_prototipo
from motor.objeto_js import clave_js, igual_estricto, ordenar_claves, ordenar_v8, verdadero
from motor.timsort_v8 import ordenar_v8_completo


def _menor(x: str, y: str) -> bool:
    return orden_utf16_js(x) < orden_utf16_js(y)


def _num_paralelos(catalogo: Mapping[str, Any], curso: str) -> int:
    """``(catalogo.cursoParalelos[curso] || []).length``."""
    cp = catalogo["cursoParalelos"]
    k = clave_js(curso)
    sin_prototipo(cp, k, "asignatura")
    v = cp.get(k)
    return len(v) if verdadero(v) else 0


def choques_de_malla(entradas: Sequence[Mapping[str, Any]], config: Mapping[str, Any] | None,
                     catalogo: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Pares de paralelos de ``entradas`` (las clases de un bloque) que chocan en la malla.

    ``[{a, b, semestre, carreras, sinAlternativa}]`` con ``a < b`` (UTF-16), un par una
    sola vez; ``carreras`` las comunes (sin «sin carrera»); ``sinAlternativa`` si una de
    las dos asignaturas tiene un solo paralelo en el catálogo.

    Origen: PF_App.html › choquesDeMalla
    """
    norm = normalizacion_de(catalogo)  # el modo con que se armó el catálogo (Sesión RC1b)
    out = []
    vistos: set[str] = set()
    for i in range(len(entradas)):
        for j in range(i + 1, len(entradas)):
            a, b = entradas[i]["paralelo"], entradas[j]["paralelo"]
            ca, cb = norm.curso(a), norm.curso(b)
            if ca == cb:
                continue
            sa, sb = semestre_de(config, ca), semestre_de(config, cb)
            if not sa or sa != sb:
                continue
            de_b = carreras_de(config, cb)
            comunes = [c for c in carreras_de(config, ca)
                       if not igual_estricto(c, SIN_CARRERA) and any(igual_estricto(c, x) for x in de_b)]
            if not comunes:
                continue
            k = "|".join(sorted([a, b], key=orden_utf16_js))
            if k in vistos:
                continue
            vistos.add(k)
            sin_alt = _num_paralelos(catalogo, ca) == 1 or _num_paralelos(catalogo, cb) == 1
            menor = _menor(a, b)
            out.append({"a": a if menor else b, "b": b if menor else a, "semestre": sa, "carreras": comunes,
                        "sinAlternativa": sin_alt})
    return out


def _comparar(a: Mapping[str, Any], b: Mapping[str, Any]) -> float:
    r = int(b["sinAlternativa"]) - int(a["sinAlternativa"])
    if r:
        return r
    d = numero_js(a["semestre"]) - numero_js(b["semestre"])
    if verdadero(d):
        return d
    return -1 if _menor(a["a"], b["a"]) else 1


def choques_de_malla_todos(catalogo: Mapping[str, Any], config: Mapping[str, Any] | None,
                           carreras: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Todos los choques de malla del horario, por par de paralelos con sus bloques (0…34).

    ``carreras`` es el filtro de la vista (``{codigo: True}``; vacío o ``None``: todas):
    queda un par si alguna de sus carreras comunes está marcada. Orden: sin alternativa
    primero, semestre (número) y ``a``.

    El comparador da 1 en los dos sentidos cuando dos pares tienen la misma ``a``; el
    ``sort`` de V8 (y el de Python) solo pregunta «¿es menor?», así que eso actúa como un
    empate estable. Con un semestre que no es número («Electivo») el comparador deja de ser
    un orden y el resultado es el del algoritmo de V8 14.6, también con 64 pares o más
    (``timsort_v8``; antes lanzaba ``NotImplementedError``: revisión de la Sesión 12, H1).

    Origen: PF_App.html › choquesDeMallaTodos
    """
    por_par: dict[str, dict[str, Any]] = {}
    entradas = catalogo["entradas"]
    for id_bloque in range(35):
        del_bloque = [e for e in entradas if igual_estricto(e["bloque"], id_bloque) and not verdadero(e.get("replica"))]
        for x in choques_de_malla(del_bloque, config, catalogo):
            k = x["a"] + "|" + x["b"]
            if k not in por_par:
                por_par[k] = {"a": x["a"], "b": x["b"], "semestre": x["semestre"], "carreras": x["carreras"],
                              "sinAlternativa": x["sinAlternativa"], "bloques": []}
            por_par[k]["bloques"].append(id_bloque)
    marcadas = carreras or {}
    lista = [x for x in ordenar_claves(por_par).values()
             if not marcadas or any(verdadero(marcadas.get(clave_js(c))) for c in x["carreras"])]
    total = all(not math.isnan(numero_js(x["semestre"])) for x in lista)
    return ordenar_v8(lista, _comparar, total=True) if total else ordenar_v8_completo(lista, _comparar)


def texto_choque_malla(x: Mapping[str, Any], fotografia: Sequence[Any], catalogo: Mapping[str, Any],
                       replicas: object = None) -> dict[str, Any]:
    """Qué hace la simulación con quienes llevan las dos asignaturas de un choque de malla.

    El original arma HTML; aquí ``{texto, resaltados}``: ``texto`` es el del original sin
    etiquetas ni entidades y ``resaltados`` las partes en negrita (``clase`` «peor» en la
    de alumnos con choque) [PROP]. Las cifras de alumnos se dividen por ``replicas``.

    Origen: PF_App.html › textoChoqueMalla
    """
    r = replicas if verdadero(replicas) else 1
    norm = normalizacion_de(catalogo)
    ca, cb = norm.curso(x["a"]), norm.curso(x["b"])
    ambos = en_estos = 0
    for fila in fotografia:
        pa = pb = None
        for p in fila or []:
            c = norm.curso(p)
            if c == ca:
                pa = p
            if c == cb:
                pb = p
        if verdadero(pa) and verdadero(pb):
            ambos += 1
            if pa == x["a"] and pb == x["b"]:
                en_estos += 1
    resaltados = []
    t = (x["a"] + " y " + x["b"] + " son del semestre " + x["semestre"] + " de " + ", ".join(x["carreras"])
         + " y coinciden. ")
    if x["sinAlternativa"]:
        unico = ca if _num_paralelos(catalogo, ca) == 1 else cb
        otro = x["b"] if unico == ca else x["a"]
        negrita = unico + " tiene un solo paralelo: quien va al día con la malla no puede tomar " + otro + "."
        resaltados.append({"texto": negrita, "clase": None})
        t += negrita + " "
    else:
        # Solo usa sinChoque y total, que no dependen de cómo se cuentan las ventanas (RC3).
        comb = combinaciones(catalogo, [ca, cb], modo_ventanas=VENTANAS_ANTIGUO)
        t += ("Hay alternativa: " + fmt(comb["sinChoque"]) + " de " + fmt(comb["total"])
              + " combinaciones de paralelos no chocan. ")
    if not ambos:
        return {"texto": t + "En la simulación nadie lleva ambas asignaturas este semestre.", "resaltados": resaltados}
    t += fmt(ambos / r) + " alumnos llevan ambas asignaturas: "
    if en_estos:
        negrita = fmt(en_estos / r) + " quedan en estos dos paralelos, con choque."
        resaltados.append({"texto": negrita, "clase": "peor"})
        t += negrita
    else:
        t += "la simulación los pone en otros paralelos, así que no chocan."
    return {"texto": t, "resaltados": resaltados}


def chocan_entre(paralelos: Sequence[Any], indice: Mapping[str, Sequence[Any]]) -> int:
    """Alumnos (simulados) que tienen a la vez dos o más de los paralelos de la lista.

    Origen: PF_App.html › chocanEntre
    """
    if len(paralelos) < 2:
        return 0
    cuenta: dict[Any, int] = {}
    for p in paralelos:
        k = clave_js(p)
        sin_prototipo(indice, k, "paralelo")
        for a in indice.get(k) or []:
            cuenta[a] = cuenta.get(a, 0) + 1
    return sum(1 for n in cuenta.values() if n > 1)


__all__ = ["chocan_entre", "choques_de_malla", "choques_de_malla_todos", "texto_choque_malla"]
