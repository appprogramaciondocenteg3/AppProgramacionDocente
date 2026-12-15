"""Conflictos de profesores (R-DIA-03) y los del profesor de una clase que se va a agregar.

HANDOFF §4.5, §4.9; specs/diagnosticos-exportar/SPEC.md. Modo ``"antiguo"`` (por
defecto): como el original, todo informativo. Modo ``"v07"`` (V-07 confirmado el
2026-12-10): los mismos conflictos, en el mismo orden, con ``codigo`` y ``tipo``
(``ocupado`` es duro, ``no_disponible`` es blando), con los nombres de
``recursos.conflictos_con_codigo`` y ``movimientos/detalle.py``.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from motor.catalogo import normalizacion_de, texto
from motor.diagnosticos.comun import entradas_con_profesores
from motor.formato import numero_js, orden_utf16_js
from motor.movimientos.detalle import BLANDO, DURO
from motor.objeto_js import clave_js, igual_estricto, leer, ordenar_claves, ordenar_v8, verdadero
from motor.recursos import nombre_comparable, profesores_de_clase, puede_en_bloque

MODOS_PROFESORES = ("antiguo", "v07")


def _modo(modo: str) -> None:
    if modo not in MODOS_PROFESORES:
        raise ValueError(f"modo desconocido: {modo!r} (se espera uno de {MODOS_PROFESORES})")


def profesores_asig(paralelo: str, tipo: str, catalogo: Mapping[str, Any], recursos: Mapping[str, Any],
                    config: Mapping[str, Any] | None, profesores_cursos: Mapping[str, Any] | None = None,
                    curso: str | None = None) -> list[str]:
    """Profesor(es) de la clase que se va a agregar al paralelo: la columna Profesores de
    CursosYProfes (``profesores_cursos``) o la de sus clases en la grilla (no ayudantías),
    con la regla de cátedra y taller (R-PRO-01). Una ayudantía no tiene profesor.

    Origen: PF_App.html › profesoresAsig
    """
    curso = normalizacion_de(catalogo).curso(paralelo) if curso is None else curso
    e = next((x for x in catalogo["entradas"] if x["paralelo"] == paralelo and x.get("actividad") != "AYUDANTIA"
              and texto(x.get("profesor"))), None)
    de_cursos = leer(profesores_cursos or {}, clave_js(paralelo))
    texto_prof = de_cursos if verdadero(de_cursos) else (texto(e.get("profesor")) if e else "")
    if not verdadero(texto_prof) or tipo == "AYUDANTIA":
        return []
    con_taller_d = recursos.get("conTaller")
    mallas = (config or {}).get("horasMallas")
    horas = leer(mallas if verdadero(mallas) else {}, clave_js(curso))
    taller = leer(horas, "TALLER") if isinstance(horas, Mapping) else None
    con_taller = (verdadero(leer(con_taller_d if verdadero(con_taller_d) else {}, clave_js(paralelo)))
                  or (taller is not None and numero_js(taller) > 0))
    return profesores_de_clase(texto_prof, tipo, con_taller)


def conflictos_profesor_asig(id_bloque: int, paralelo: str, tipo: str, catalogo: Mapping[str, Any],
                             recursos: Mapping[str, Any], config: Mapping[str, Any] | None,
                             profesores_cursos: Mapping[str, Any] | None = None, curso: str | None = None,
                             modo: str = "antiguo") -> list[Any]:
    """Impedimentos del profesor de la clase que se agrega en ``id_bloque``: «{P} no está
    disponible en ese bloque» y «{P} ya hace clases en ese bloque ({paralelo})».

    Modo ``"antiguo"``: los textos. Modo ``"v07"``: ``[{codigo, tipo, texto, profesor,
    paralelos?}]`` en el mismo orden.

    Origen: PF_App.html › conflictosProfesorAsig
    """
    _modo(modo)
    out: list[Any] = []
    entradas = entradas_con_profesores(catalogo, recursos)
    for n in profesores_asig(paralelo, tipo, catalogo, recursos, config, profesores_cursos, curso):
        if puede_en_bloque(recursos, n, id_bloque) is False:
            t = n + " no está disponible en ese bloque"
            out.append(t if modo == "antiguo" else {"codigo": "no_disponible", "tipo": BLANDO, "texto": t,
                                                    "profesor": n})
        cn = nombre_comparable(n)
        otra = next((e for e in entradas if igual_estricto(e["bloque"], id_bloque) and not verdadero(e.get("replica"))
                     and e["paralelo"] != paralelo
                     and any(nombre_comparable(x) == cn for x in (e.get("profesores") or []))), None)
        if otra:
            t = n + " ya hace clases en ese bloque (" + otra["paralelo"] + ")"
            out.append(t if modo == "antiguo" else {"codigo": "ocupado", "tipo": DURO, "texto": t, "profesor": n,
                                                    "paralelos": [otra["paralelo"]]})
    return out


def _id(b: str) -> int | float:
    """``Number(b)`` de una clave de bloque; entero si lo es."""
    x = numero_js(b)
    return int(x) if math.isfinite(x) and x == int(x) else x


def conflictos_de_profesores(catalogo: Mapping[str, Any], recursos: Mapping[str, Any],
                             modo: str = "antiguo") -> list[dict[str, Any]]:
    """Por profesor: bloques con dos o más clases de paralelos distintos (``dobles``) y
    bloques fuera de su disponibilidad (``noDisp``), cada uno con sus clases. Sin
    ayudantías (sus clases no tienen profesor) ni réplicas. Orden: más dobles, más fuera de
    disponibilidad y nombre.

    Modo ``"v07"``: cada bloque de ``dobles`` lleva ``codigo: "ocupado"`` y ``tipo:
    "duro"``; los de ``noDisp``, ``codigo: "no_disponible"`` y ``tipo: "blando"``; el
    profesor, ``bloqueado`` si tiene alguno duro.

    Origen: PF_App.html › conflictosDeProfesores
    """
    _modo(modo)
    por_profe: dict[str, dict[str, Any]] = {}
    con_taller = recursos.get("conTaller")
    con_taller = con_taller if verdadero(con_taller) else {}
    for e in entradas_con_profesores(catalogo, recursos):
        if verdadero(e.get("replica")):
            continue
        for n in e.get("profesores") or []:
            x = por_profe.setdefault(nombre_comparable(n), {"nombre": n.upper(), "bloques": {}})
            b = x["bloques"].setdefault(clave_js(e["bloque"]), [])
            if not any(y["paralelo"] == e["paralelo"] for y in b):
                b.append({"paralelo": e["paralelo"], "actividad": e.get("actividad"), "texto": texto(e.get("profesor")),
                          "conTaller": verdadero(leer(con_taller, clave_js(e["paralelo"]))), "columna": e["columna"]})
    out = []
    for x in ordenar_claves(por_profe).values():
        dobles, no_disp = [], []
        for b, cl in ordenar_claves(x["bloques"]).items():
            i = _id(b)
            if len(cl) > 1:
                dobles.append({"id": i, "clases": cl} if modo == "antiguo" else
                              {"id": i, "clases": cl, "codigo": "ocupado", "tipo": DURO})
            if puede_en_bloque(recursos, x["nombre"], i) is False:
                no_disp.append({"id": i, "clases": cl} if modo == "antiguo" else
                               {"id": i, "clases": cl, "codigo": "no_disponible", "tipo": BLANDO})
        if dobles or no_disp:
            fila: dict[str, Any] = {"nombre": x["nombre"], "dobles": dobles, "noDisp": no_disp}
            if modo == "v07":
                fila["bloqueado"] = bool(dobles)
            out.append(fila)
    distintos = len({orden_utf16_js(x["nombre"]) for x in out}) == len(out)
    return ordenar_v8(out, lambda a, b: (len(b["dobles"]) - len(a["dobles"]))
                      or (len(b["noDisp"]) - len(a["noDisp"]))
                      or (-1 if orden_utf16_js(a["nombre"]) < orden_utf16_js(b["nombre"]) else 1), total=distintos)


__all__ = ["MODOS_PROFESORES", "conflictos_de_profesores", "conflictos_profesor_asig", "profesores_asig"]
