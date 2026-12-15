"""Horas de cada paralelo en la grilla contra las que pide MALLAS, y paralelos sin clases.

HANDOFF §4.9 y §6; specs/diagnosticos-exportar/SPEC.md. 2 horas por bloque y tipo de
clase: un bloque en dos salas o con su réplica cuenta una vez.
"""

from __future__ import annotations

import math
import numbers
import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import normalizacion_de, texto
from motor.catalogo.grilla import celda
from motor.formato import numero_js, orden_utf16_js, texto_js
from motor.movimientos.estado import sin_prototipo
from motor.objeto_js import PROTOTIPO, clave_js, leer, ordenar_claves, ordenar_v8, verdadero

# Origen: PF_Todo.gs › PF_TIPOS_HORAS
TIPOS_HORAS = ("CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO")


def horas_del_paralelo(catalogo: Mapping[str, Any], paralelo: str) -> dict[str, Any]:
    """``{actividad: horas}`` del paralelo en la grilla (2 por bloque distinto; sin réplicas).

    Una clase sin actividad cuenta como «(sin actividad)».

    Origen: PF_Todo.gs › pfHorasDelParalelo_
    """
    por_tipo: dict[str, set[str]] = {}
    for e in catalogo["entradas"]:
        if e["paralelo"] != paralelo or verdadero(e.get("replica")):
            continue
        t = e.get("actividad") if verdadero(e.get("actividad")) else "(sin actividad)"
        t = clave_js(t)
        sin_prototipo(por_tipo, t, "actividad")
        por_tipo.setdefault(t, set()).add(texto_js(e["bloque"]))
    return {t: 2 * len(bloques) for t, bloques in ordenar_claves(por_tipo).items()}


def _impar(b: object) -> bool:
    """``b % 2`` es verdadero (también un decimal o un negativo impar)."""
    if isinstance(b, numbers.Integral):
        return int(b) % 2 != 0
    return verdadero(math.fmod(float(b), 2))  # type: ignore[arg-type]


def compara_horas(tiene: Mapping[str, Any], debe: Mapping[str, Any] | None) -> dict[str, Any]:
    """Compara las horas que tiene un paralelo con las que pide MALLAS.

    ``{tipos: [{tipo, tiene, debe}], faltan, sobran, otras, impar}``: ``tipos`` solo los de
    ``TIPOS_HORAS`` que tienen o deben algo; las actividades que no son de la malla van a
    ``otras`` y suman a ``sobran``; ``impar`` si MALLAS pide horas impares en algún tipo y
    el total calza (no se reparten en bloques de 2: solo se avisa).

    Origen: PF_Todo.gs › pfComparaHoras_
    """
    debe_d = debe if verdadero(debe) else {}
    tipos, otras = [], []
    faltan: Any = 0
    sobran: Any = 0
    for t in TIPOS_HORAS:
        a = tiene.get(t) if verdadero(tiene.get(t)) else 0
        b = debe_d.get(t) if verdadero(debe_d.get(t)) else 0
        if verdadero(a) or verdadero(b):
            tipos.append({"tipo": t, "tiene": a, "debe": b})
        if a < b:
            faltan += b - a
        if a > b:
            sobran += a - b
    for t, v in ordenar_claves(tiene).items():
        if t not in TIPOS_HORAS:
            otras.append(t)
            sobran += v
    total_tiene: Any = 0
    total_debe: Any = 0
    impar = False
    for v in ordenar_claves(tiene).values():
        total_tiene += v
    for t in TIPOS_HORAS:
        b = debe_d.get(t) if verdadero(debe_d.get(t)) else 0
        total_debe += b
        if _impar(b):
            impar = True
    return {"tipos": tipos, "faltan": faltan, "sobran": sobran, "otras": otras,
            "impar": impar and total_tiene == total_debe}


def revisar_horas(catalogo: Mapping[str, Any], horas_mallas: Mapping[str, Any],
                  paralelos_cursos: Sequence[Any] | None = None) -> list[dict[str, Any]]:
    """Paralelos cuyas horas no calzan con MALLAS: los del catálogo y los de CursosYProfes
    sin clases (si su asignatura está en el catálogo). Cada uno es lo de ``compara_horas``
    más ``paralelo``, ``curso`` y ``sinHorario``. Orden: los impares al final, después el
    mayor desajuste (faltan + sobran) y el paralelo.

    Origen: PF_Todo.gs › pfRevisarHoras_
    """
    norm = normalizacion_de(catalogo)  # el modo con que se armó el catálogo (Sesión RC1b)
    bpp = catalogo["bloquesPorParalelo"]
    revisar = list(catalogo["paralelos"])
    set_as = catalogo.get("setAsignaturas")
    set_as = set_as if verdadero(set_as) else {}
    for p in paralelos_cursos or []:
        if verdadero(leer(bpp, clave_js(p))) or any(x == p for x in revisar):
            continue
        if verdadero(leer(set_as, clave_js(norm.curso(p)))):
            revisar.append(p)
    salida = []
    for p in revisar:
        curso = norm.curso(p)
        sin_prototipo(horas_mallas, clave_js(curso), "asignatura")
        debe = horas_mallas.get(curso)
        if not verdadero(debe):
            continue
        c = compara_horas(horas_del_paralelo(catalogo, p), debe)
        if not verdadero(c["faltan"]) and not verdadero(c["sobran"]):
            continue
        c["paralelo"] = p
        c["curso"] = curso
        c["sinHorario"] = not verdadero(leer(bpp, clave_js(p)))
        salida.append(c)
    distintos = len({orden_utf16_js(c["paralelo"]) for c in salida}) == len(salida)
    return ordenar_v8(salida, lambda a, b: (int(a["impar"]) - int(b["impar"]))
                      or ((b["faltan"] + b["sobran"]) - (a["faltan"] + a["sobran"]))
                      or (-1 if orden_utf16_js(a["paralelo"]) < orden_utf16_js(b["paralelo"]) else 1),
                      total=distintos)


def texto_horas(c: Mapping[str, Any]) -> str:
    """«cátedra 4/4 · ayudantía 0/2»: horas que tiene / que pide la malla, y las otras
    actividades («otra (no está en la malla)»).

    Origen: PF_Todo.gs › pfTextoHoras_
    """
    partes = [t["tipo"].lower().replace("catedra", "cátedra", 1).replace("ayudantia", "ayudantía", 1) + " "
              + texto_js(t["tiene"]) + "/" + texto_js(t["debe"]) for t in c["tipos"]]
    partes += [o.lower() + " (no está en la malla)" for o in c["otras"]]
    return " · ".join(partes)


def _encabezado(t: object) -> str:
    """``pfTexto_(t).toUpperCase()`` sin tildes (NFD sin las marcas U+0300…U+036F)."""
    s = unicodedata.normalize("NFD", texto(t).upper())
    return "".join(ch for ch in s if not 0x300 <= ord(ch) <= 0x36F)


def horas_de_mallas(datos: Sequence[Any]) -> dict[str, dict[str, Any]]:
    """De la matriz de MALLAS a ``{clave: {CATEDRA, AYUDANTIA, TALLER, LABORATORIO}}`` en horas.

    Columnas por encabezado (sin tildes ni mayúsculas); la clave en «CLAVE» o en la
    primera columna; vale la primera fila de cada clave; lo que no es número es 0. Sin
    ninguna de las cuatro columnas: ``{}``.

    Origen: PF_Todo.gs › pfHorasDeMallas_
    """
    enc = [_encabezado(t) for t in (datos[0] if datos and verdadero(datos[0]) else [])]

    def indice(nombre: str) -> int:
        return enc.index(nombre) if nombre in enc else -1

    col = {t: indice(t) for t in TIPOS_HORAS}
    col_clave = indice("CLAVE") if indice("CLAVE") >= 0 else 0
    if all(c < 0 for c in col.values()):
        return {}
    horas: dict[str, dict[str, Any]] = {}
    for i in range(1, len(datos)):
        fila = datos[i] if verdadero(datos[i]) else []
        clave = texto(celda(fila, col_clave))
        if not clave or (clave in horas and verdadero(horas[clave])) or (clave not in horas and clave in PROTOTIPO):
            continue
        h = {}
        for t, c in col.items():
            v = numero_js(celda(fila, c)) if c >= 0 else 0
            h[t] = v if c < 0 or verdadero(v) else 0
        horas[clave] = h
    return ordenar_claves(horas)


def paralelos_sin_clases(config: Mapping[str, Any] | None, catalogo: Mapping[str, Any]) -> list[Any]:
    """Paralelos de CursosYProfes (``cfg.paralelosCursos``) del semestre que no tienen
    clases en la grilla, sin los de servicio, con ``sort()`` (UTF-16). «Del semestre»: en
    ``cfg.asignaturasSemestre`` si la lista tiene algo; si no, en el catálogo.

    No es ``pfParalelosSinHorario_`` (``cambios.paralelos_sin_horario``): ver el SPEC.

    Origen: PF_App.html › paralelosSinHorario
    """
    config = config or {}
    norm = normalizacion_de(catalogo)
    bpp = catalogo["bloquesPorParalelo"]
    set_as = catalogo.get("setAsignaturas")
    set_as = set_as if verdadero(set_as) else {}
    semestre = config.get("asignaturasSemestre")
    semestre = semestre if verdadero(semestre) else []
    cursos = config.get("paralelosCursos")
    lista = []
    for p in (cursos if verdadero(cursos) else []):
        cur = norm.curso(p)
        del_semestre = (any(x == cur for x in semestre) if len(semestre)
                        else verdadero(leer(set_as, clave_js(cur))))
        if verdadero(leer(bpp, clave_js(p))) or not del_semestre or norm.externo(p):
            continue
        lista.append(p)
    return sorted(lista, key=orden_utf16_js)


def horas_faltantes(config: Mapping[str, Any] | None, catalogo: Mapping[str, Any], paralelo: str) -> dict[str, Any]:
    """Horas que le faltan al paralelo por tipo, según MALLAS: ``{CATEDRA: 4, AYUDANTIA: 2}``.

    Origen: PF_App.html › horasFaltantes
    """
    mallas = (config or {}).get("horasMallas")
    mallas = mallas if verdadero(mallas) else {}
    debe = leer(mallas, clave_js(normalizacion_de(catalogo).curso(paralelo)))
    debe = debe if isinstance(debe, Mapping) else {}
    tiene = horas_del_paralelo(catalogo, paralelo)
    f = {}
    for t in TIPOS_HORAS:
        x = (debe.get(t) if verdadero(debe.get(t)) else 0) - (tiene.get(t) if verdadero(tiene.get(t)) else 0)
        if x > 0:
            f[t] = x
    return f


__all__ = ["TIPOS_HORAS", "compara_horas", "horas_de_mallas", "horas_del_paralelo", "horas_faltantes",
           "paralelos_sin_clases", "revisar_horas", "texto_horas"]
