"""Profesor por actividad (V-10, Sesión RC5; specs/profesor-actividad/SPEC.md).

Regla confirmada por Ignacio [CONF Ignacio 2026-12-10 y 2026-12-14]: el profesor se registra
por actividad. Al importar, la regla antigua «A, B» (R-PRO-02, ``recursos.profesores_de_clase``)
da para cada actividad un valor **deducido y corregible**; si viene la hoja
«ProfesoresPorActividad» (paralelo, actividad, profesor), esa manda.

Va aparte del código portado (ARQUITECTURA A10): ``recursos.construir_recursos`` sin ``tabla``
sigue igual que el original. La **tabla** es lo que manda sobre lo deducido:

    {paralelo: {actividad: {"profesores": [nombres], "origen": "hoja" | "editada"}}}

Solo guarda lo que no es deducido [PROP]: lo deducido se vuelve a calcular de la grilla de
ahora (un movimiento o un cambio de la celda Profesores lo cambian), y lo de la hoja o
corregido no. Los paralelos son ids del catálogo, leídos con su mismo modo de normalización
(``tabla_desde_hoja``). Las ayudantías no atan al profesor (R-PRO-01 [OBS], se conserva).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from motor.catalogo.modo import Normalizacion, normalizacion_de
from motor.catalogo.normalizacion import texto
from motor.objeto_js import clave_js, leer, verdadero
from motor.recursos import ACTIVIDADES_CON_PROFESOR, paralelos_con_taller, profesores_de_clase

Tabla = dict[str, dict[str, dict[str, Any]]]

ORIGENES = ("deducida", "hoja", "editada")
# Orden de las actividades en la salida [PROP]: el de PF_ACTIVIDADES_CON_PROFESOR.
ORDEN_ACTIVIDADES = tuple(ACTIVIDADES_CON_PROFESOR)


def _con_profesor(actividad: object) -> bool:
    return isinstance(actividad, str) and actividad in ACTIVIDADES_CON_PROFESOR


def limpiar_nombres(nombres: Iterable[object]) -> list[str]:
    """Nombres recortados, sin vacíos ni «()» y sin repetir (sin distinguir mayúsculas,
    como ``profesorEnBloque``): el primero que aparece se queda con su escritura."""
    salida: list[str] = []
    vistos: set[str] = set()
    for n in nombres:
        t = texto(n)
        if t and t != "()" and t.upper() not in vistos:
            vistos.add(t.upper())
            salida.append(t)
    return salida


def tabla_desde_hoja(filas: Sequence[Mapping[str, Any]] | None, normalizacion: Normalizacion) -> Tabla:
    """La tabla (origen ``"hoja"``) desde las filas de «ProfesoresPorActividad» que lee la
    importación (``{paralelo, actividad, profesor}``; 13a, ya validadas).

    ``normalizacion``: la del catálogo, para que el paralelo sea el mismo id que el de sus
    clases (la 13a lo deja en ``"v09"``). Varias filas del mismo paralelo y actividad suman
    profesores, en orden. Una fila cuyo paralelo no se puede leer en ese modo se salta
    (``casos_dudosos`` no la ve: la importación ya la informó). Las ayudantías entran a la
    tabla pero no atan al profesor (R-PRO-01).
    """
    tabla: Tabla = {}
    for fila in filas or []:
        paralelo = normalizacion.paralelo_comparable(fila.get("paralelo"))
        actividad = texto(fila.get("actividad")).upper()
        nombres = limpiar_nombres([fila.get("profesor")])
        if paralelo is None or not actividad or not nombres:
            continue
        celda = tabla.setdefault(paralelo, {}).setdefault(actividad, {"profesores": [], "origen": "hoja"})
        celda["profesores"] = limpiar_nombres(celda["profesores"] + nombres)
    return tabla


def _clases(catalogo: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Las clases que atan al profesor: no réplicas, de cátedra, taller o laboratorio."""
    return [e for e in catalogo.get("entradas") or []
            if not verdadero(e.get("replica")) and _con_profesor(e.get("actividad"))]


def _deducidas(catalogo: Mapping[str, Any], horas_mallas: Mapping[str, Any] | None
               ) -> tuple[dict[str, dict[str, list[str]]], dict[str, dict[str, list[str]]]]:
    """``(nombres, textos)`` por paralelo y actividad: los nombres que da R-PRO-02 (unidos,
    en orden) y los textos distintos de la celda Profesores de esas clases."""
    entradas = catalogo.get("entradas") or []
    con_taller = paralelos_con_taller(entradas, horas_mallas, normalizacion=normalizacion_de(catalogo))
    nombres: dict[str, dict[str, list[str]]] = {}
    textos: dict[str, dict[str, list[str]]] = {}
    for e in _clases(catalogo):
        p, a = clave_js(e["paralelo"]), e["actividad"]
        ps = profesores_de_clase(e.get("profesor"), a, leer(con_taller, p))
        lista = nombres.setdefault(p, {}).setdefault(a, [])
        lista[:] = limpiar_nombres(lista + ps)
        t = texto(e.get("profesor"))
        vistos = textos.setdefault(p, {}).setdefault(a, [])
        if t not in vistos:
            vistos.append(t)
    return nombres, textos


def _ordenar(por_actividad: Mapping[str, Any]) -> dict[str, Any]:
    conocidas = [a for a in ORDEN_ACTIVIDADES if a in por_actividad]
    return {a: por_actividad[a] for a in conocidas + [a for a in por_actividad if a not in conocidas]}


def profesores_por_actividad(catalogo: Mapping[str, Any], horas_mallas: Mapping[str, Any] | None = None,
                             tabla: Mapping[str, Mapping[str, Mapping[str, Any]]] | None = None
                             ) -> dict[str, dict[str, dict[str, Any]]]:
    """El profesor de cada actividad de cada paralelo, con su origen (V-10):

    ``{paralelo: {actividad: {"profesores": [...], "origen": "deducida" | "hoja" | "editada"}}}``.

    Lo deducido sale de R-PRO-02 sobre las clases del catálogo (no réplicas, de cátedra,
    taller o laboratorio): los nombres de todas sus clases, unidos en orden. Lo que trae la
    ``tabla`` manda sobre eso, por paralelo y actividad; lo que no trae sigue deducido [PROP].
    Una entrada de la tabla sin clases (un paralelo o una actividad que no está en la grilla)
    también sale, para que se vea (``casos_dudosos`` la marca). Paralelos en el orden de sus
    clases y después los de la tabla; actividades en el orden de ``ORDEN_ACTIVIDADES``.
    """
    nombres, _ = _deducidas(catalogo, horas_mallas)
    salida: dict[str, dict[str, dict[str, Any]]] = {
        p: {a: {"profesores": list(ns), "origen": "deducida"} for a, ns in acts.items()}
        for p, acts in nombres.items()}
    for p, acts in (tabla or {}).items():
        for a, celda in acts.items():
            salida.setdefault(p, {})[a] = {"profesores": list(celda["profesores"]), "origen": celda["origen"]}
    return {p: _ordenar(acts) for p, acts in salida.items()}


def casos_dudosos(catalogo: Mapping[str, Any], horas_mallas: Mapping[str, Any] | None = None,
                  tabla: Mapping[str, Mapping[str, Mapping[str, Any]]] | None = None) -> list[dict[str, Any]]:
    """Casos para el informe de importación (V-10), en el orden de las clases y después de la tabla.

    ``[{codigo, paralelo, actividad?, nombres?, texto}]``, con ``codigo``:

    - ``mas_de_dos_nombres``: una celda Profesores del paralelo trae más de dos nombres
      (R-PRO-02 reparte dos; con taller, desde el tercero no van a ninguna actividad).
    - ``varios_sin_taller``: una celda trae dos nombres y el paralelo no tiene taller: los
      dos quedan en la cátedra (y en el laboratorio), aunque alguno haga otra actividad.
    Uno de los dos por paralelo, con ``nombres``: todos los de sus celdas, sin repetir.
    - ``textos_distintos``: las clases de una misma actividad del paralelo traen textos
      distintos en la celda Profesores.
    - ``tabla_sin_clases``: la tabla nombra una actividad que el paralelo no tiene en la
      grilla (sin efecto en los profesores de ninguna clase).

    Los tres primeros solo cuentan para lo que sigue deducido: si la tabla ya trae todas
    las actividades de ese paralelo (o esa actividad), dejan de ser dudosos [PROP].
    """
    nombres, textos = _deducidas(catalogo, horas_mallas)
    con_taller = paralelos_con_taller(catalogo.get("entradas") or [], horas_mallas,
                                      normalizacion=normalizacion_de(catalogo))
    tabla = tabla or {}
    salida: list[dict[str, Any]] = []
    for p, acts in textos.items():
        deducidas = [a for a in acts if a not in (tabla.get(p) or {})]
        if not deducidas:
            continue
        textos_p = limpiar_nombres(t for a in deducidas for t in acts[a])
        por_texto = [limpiar_nombres(t.split(",")) for t in textos_p]
        largo = max((len(x) for x in por_texto), default=0)
        partes = limpiar_nombres(n for x in por_texto for n in x)
        if largo > 2:
            salida.append({"codigo": "mas_de_dos_nombres", "paralelo": p, "nombres": partes,
                           "texto": f"{p}: la celda Profesores trae {largo} nombres; la regla «A, B» reparte dos."})
        elif largo == 2 and not verdadero(leer(con_taller, p)):
            salida.append({"codigo": "varios_sin_taller", "paralelo": p, "nombres": partes,
                           "texto": f"{p}: {' y '.join(partes)} quedan en la cátedra porque el paralelo no tiene taller."})
        for a in deducidas:
            if len(acts[a]) > 1:
                salida.append({"codigo": "textos_distintos", "paralelo": p, "actividad": a,
                               "texto": f"{p}: las clases de {a} traen profesores distintos ({' / '.join(acts[a])})."})
    for p, acts in tabla.items():
        for a in acts:
            if a in ACTIVIDADES_CON_PROFESOR and a not in (nombres.get(p) or {}):
                salida.append({"codigo": "tabla_sin_clases", "paralelo": p, "actividad": a,
                               "texto": f"{p}: la tabla de profesores por actividad nombra {a}, que no tiene clases."})
    return salida


def profesores_con_tabla(entrada: Mapping[str, Any], tabla: Mapping[str, Mapping[str, Mapping[str, Any]]] | None
                         ) -> list[str] | None:
    """Los profesores que la tabla da a la clase de ``entrada``, o ``None`` si sigue deducida
    (réplica, ayudantía o sin fila en la tabla)."""
    if not tabla or verdadero(entrada.get("replica")) or not _con_profesor(entrada.get("actividad")):
        return None
    celda = (tabla.get(clave_js(entrada.get("paralelo"))) or {}).get(entrada["actividad"])
    return None if celda is None else list(celda["profesores"])


def aplicar_tabla(copia: dict[str, Any], tabla: Mapping[str, Mapping[str, Mapping[str, Any]]]) -> None:
    """Pone en la copia de una entrada (``construir_recursos``) los profesores de la tabla, si
    los trae. Si quedan vacíos, vacía también ``profesor``: con ``profesores`` vacío,
    ``profesor_del_paralelo`` y ``conflictos`` vuelven a deducir del texto."""
    ps = profesores_con_tabla(copia, tabla)
    if ps is not None:
        copia["profesores"] = ps
        if not ps:
            copia["profesor"] = ""


__all__ = ["ORDEN_ACTIVIDADES", "ORIGENES", "Tabla", "aplicar_tabla", "casos_dudosos", "limpiar_nombres", "profesores_con_tabla",
           "profesores_por_actividad", "tabla_desde_hoja"]
