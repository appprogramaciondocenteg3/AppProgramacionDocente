"""Resumen de una fotografía en cifras por semestre (R-MET-05). Origen: PF_Todo.gs l. 2664-2703.

A diferencia de las métricas, estas cifras **ya están divididas por R**. La FO no
forma parte del resumen (V-12, [CONF Ignacio 2026-12-10]).
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import claves_texto
from motor.formato import cortar_js, largo_js, numero_js, orden_utf16_js
from motor.metricas import desbalance_asignatura, desbalance_promedio
from motor.metricas.numeros import _dividir, _es_numero, _numero
from motor.objeto_js import PROTOTIPO, clave_js, cortar_lista_js, leer, ordenar_v8, verdadero
from motor.resumen.choques import choques_principales, menor_js


def _paralelos_ordenados(catalogo: Mapping[str, Any], asignatura: object) -> list[Any]:
    """``(catalogo.cursoParalelos[a] || []).slice().sort()``: por unidades UTF-16."""
    k = clave_js(asignatura)
    cursos = catalogo["cursoParalelos"]
    if k not in cursos and k in PROTOTIPO:
        raise TypeError(f"cursoParalelos[{k!r}].slice(...).sort is not a function")
    v = cursos.get(k)
    if not verdadero(v):
        return []
    if not isinstance(v, (list, tuple)):
        raise TypeError(f"cursoParalelos[{k!r}].slice(...).sort is not a function")
    return sorted(v, key=orden_utf16_js)


def _numero_paralelo(p: object) -> str:
    """``p.slice(-2).replace(/^0/, "")``: «AAA1001-01» → «1», «MAT1000-XX» → «XX»."""
    if not isinstance(p, str):
        raise TypeError(f"{p!r}.slice is not a function")
    s = cortar_js(p, -2)
    return s[1:] if s.startswith("0") else s


def _comparar_peores(x: Mapping[str, Any], y: Mapping[str, Any]) -> float:
    """``y.desviacion - x.desviacion || (x.curso < y.curso ? -1 : 1)``: nunca da 0 ni ``NaN``."""
    d = y["desviacion"] - x["desviacion"]
    if verdadero(d):
        return d
    return -1 if menor_js(x["curso"], y["curso"]) else 1


def _orden_total(peores: list[dict[str, Any]]) -> bool:
    """¿``_comparar_peores`` es un orden sobre ``peores``? (revisión H1 y segunda revisión R2-H1).

    Lo es si las σ no mezclan ``NaN`` con números y los cursos se comparan con ``<`` sin
    empates ni incomparables: todos texto, distintos en unidades UTF-16 (dos textos de
    Python distintos pueden ser el mismo en JS), o todos números distintos y sin ``NaN``.
    Un texto junto a un número no: ``1 < "a"`` es falso en los dos sentidos.
    """
    nan = sum(1 for p in peores if math.isnan(p["desviacion"]))
    if nan not in (0, len(peores)):
        return False
    cursos = [p["curso"] for p in peores]
    if all(isinstance(c, str) for c in cursos):
        claves = [orden_utf16_js(c) for c in cursos]
        return len(set(claves)) == len(claves)
    if all(isinstance(c, numbers.Real) for c in cursos):
        valores = [numero_js(c) for c in cursos]
        return not any(math.isnan(v) for v in valores) and len(set(valores)) == len(valores)
    return False


def _indice_cero(x: object) -> Any:
    """``x[0]`` de JS: un dict, su clave ``"0"``; una lista, su primer elemento; un texto,
    su primera unidad UTF-16; otro valor, ``None`` (undefined). ``null[0]`` lanza (R2-H2)."""
    if x is None:
        raise TypeError("Cannot read properties of null (reading '0')")
    if isinstance(x, Mapping):
        return leer({clave_js(k): v for k, v in x.items()}, "0")
    if isinstance(x, (list, tuple)):
        return x[0] if x else None
    if isinstance(x, str):
        return cortar_js(x, 0, 1) if largo_js(x) else None
    return None


def armar_resumen(catalogo: Mapping[str, Any], ocupacion: Mapping[Any, Any], estado: Mapping[str, Any],
                  replicas: object, busqueda_local: object, limite: object,
                  fotografia: Sequence[Any] | None = None) -> dict[str, Any]:
    """Cifras por semestre, asignaturas más desbalanceadas y choques más conflictivos.

    - ``R = replicas || 1``; la salida ``replicas`` es R tal cual (un texto queda texto)
      y las divisiones lo convierten como JS.
    - Alumnos, alumnos con choque, choques y desbalance se dividen por R; el porcentaje
      y las ventanas por alumno son razones y no.
    - ``peores``: las asignaturas con 2 o más paralelos, por σ de mayor a menor y, si
      empatan, por nombre; hasta ``limite || 8``. ``alumnos`` de cada paralelo es
      ``(ocupación || 0) / R`` sin redondear.
    - ``choquesTop``: los 10 pares de ``choques_principales`` por semestre; ``[]`` sin
      fotografía (``None``).

    Ejemplo (G-06): 9 alumnos, 1 con choque, ``porcentajeConChoque`` 11.11111111111111.

    Origen: PF_Todo.gs › pfArmarResumen_
    """
    r = replicas if verdadero(replicas) else 1
    rn = _numero(r)
    ocupacion = dict(ocupacion)
    claves_texto(ocupacion)
    sin_choque = _indice_cero(estado["histChoques"])
    con_carga = _numero(estado["conCarga"])
    # En double, como JS: con int de Python, 100 · conChoque sería exacto pasado 2⁵³ (R2-H3).
    con_choque = float(con_carga - _numero(sin_choque if verdadero(sin_choque) else 0))

    peores: list[dict[str, Any]] = []
    varios = 0
    for a in catalogo["asignaturas"]:
        ps = _paralelos_ordenados(catalogo, a)
        if len(ps) < 2:
            continue
        varios += 1
        d = desbalance_asignatura(ps, ocupacion, 0)
        paralelos = []
        for p in ps:
            v = leer(ocupacion, clave_js(p))
            paralelos.append({"paralelo": p, "numero": _numero_paralelo(p),
                              "alumnos": _dividir(_numero(v if verdadero(v) else 0), rn)})
        peores.append({"curso": a, "desviacion": _dividir(d["sigma"], rn),
                       "promedio": _dividir(d["media"], rn), "paralelos": paralelos})
    # Orden total salvo con una σ NaN junto a otras numéricas, una asignatura repetida o
    # cursos incomparables (``_orden_total``). Son inalcanzables desde el catálogo: ahí
    # manda el algoritmo de V8 (SPEC, H8).
    peores = ordenar_v8(peores, _comparar_peores, total=_orden_total(peores))

    choques_top = []
    if verdadero(fotografia):
        for p in choques_principales(fotografia, catalogo["bloquesPorParalelo"], 10):
            choques_top.append({
                "a": p["a"], "b": p["b"], "alumnos": _dividir(p["alumnos"], rn), "servicio": p["servicio"],
                "bloques": [{"idBloque": x["idBloque"], "bloque": x["bloque"], "alumnos": _dividir(x["alumnos"], rn)}
                            for x in p["bloques"]],
            })

    hay_carga = verdadero(estado["conCarga"])  # el valor crudo: el texto "0" es verdadero (H5)
    return {
        "busquedaLocal": verdadero(busqueda_local),
        "replicas": _numero(r) if _es_numero(r) else r,  # un int de más de 2⁵³ es el double de JS
        "alumnos": _dividir(con_carga, rn),
        "alumnosConChoque": _dividir(con_choque, rn),
        "porcentajeConChoque": _dividir(100 * con_choque, con_carga) if hay_carga else 0,
        "choques": _dividir(_numero(estado["totChoques"]), rn),
        "ventanasPorAlumno": _dividir(_numero(estado["totVentanaCruda"]), con_carga) if hay_carga else 0,
        "desbalance": _dividir(desbalance_promedio(catalogo, ocupacion), rn),
        "asignaturasConVarios": varios,
        "peores": cortar_lista_js(peores, limite if verdadero(limite) else 8),
        "choquesTop": choques_top,
    }
