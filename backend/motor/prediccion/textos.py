"""Textos de la predicción: el resumen, los incompatibles y la línea de ausentes.

Se portan letra por letra (specs/prediccion-salida): mismos saltos de línea, mismos
``Math.round`` y la coma decimal de ``textoIncompatibles_``. Los segundos los mide quien
llama (el original usa ``Date.now``) y los ``toast`` no se migran.

Origen: Prediccion.gs › ejecutarPrediccion_ (texto final y ``Logger``, l. 159-191) y
textoIncompatibles_ (l. 808).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from motor.formato import numero_js, redondear_js, texto_js
from motor.objeto_js import en_objeto, ordenar_claves, verdadero
from motor.prediccion.incompatibles import Incompatibles

_ALCANCE = ("Solo entre ramos de servicio: si uno de servicio choca con un ramo propio, el alumno toma "
            "los dos (con choque), para que se vea en el panel y se pueda mover el propio.\n")


def dividir_js(a: float, b: float) -> float:
    """``a / b`` de JS: dividir por 0 da ±Infinity o ``NaN`` en vez de lanzar."""
    if b == 0:
        if a == 0 or math.isnan(a):
            return math.nan
        return math.copysign(math.inf, a) * math.copysign(1.0, b)
    return a / b


def _fmt(x: float) -> str:
    """``String(Math.round(x * 10) / 10).replace('.', ',')``."""
    return texto_js(redondear_js(x * 10) / 10).replace(".", ",", 1)


def texto_incompatibles(inc: Incompatibles, n_simulaciones: object, *, activo: bool = True,
                        solo_servicio: bool = True) -> str:
    """Párrafo de los ramos de servicio que no se pueden tomar juntos.

    ``n_simulaciones`` es ``N_SIMULACIONES`` tal como está en los parámetros (``|| 1``);
    ``activo`` y ``solo_servicio`` son ``PRED_INCOMPAT``. Cada ``saltados`` es
    ``"postergada|por cuál"``; sin ``|`` el segundo es ``undefined``, como en JS.

    Origen: Prediccion.gs › textoIncompatibles_
    """
    if not activo:
        return ""
    alcance = _ALCANCE if solo_servicio else ""
    if not inc.pares:
        return "Ramos de servicio que no se pueden tomar juntos: ninguno con el horario actual.\n\n"
    n = numero_js(n_simulaciones) if verdadero(n_simulaciones) else 1.0
    pares = "; ".join(f"{p['a']} con {p['b']} ({', '.join(p['bloques'])})" for p in inc.pares)
    por_ramo: dict[str, dict[str, Any]] = {}
    for k, v in inc.saltados.items():
        partes = k.split("|")
        post, por = partes[0], partes[1] if len(partes) > 1 else "undefined"
        d = por_ramo.setdefault(post, {"total": 0, "por": []})
        d["total"] += v
        d["por"].append(f"{_fmt(dividir_js(v, n))} porque ya toman {por}")
    # sort con (x, y) => y.total - x.total: estable, de mayor a menor.
    lineas = [f"  · {k}: {_fmt(dividir_js(d['total'], n))} alumnos lo dejan para más adelante ({'; '.join(d['por'])})"
              for k, d in sorted(por_ramo.items(), key=lambda par: -par[1]["total"])]
    return (f"Ramos de servicio que no se pueden tomar juntos (chocan con cualquier paralelo): {pares}.\n"
            + alcance
            + ("En cada semestre simulado, en promedio:\n" + "\n".join(lineas)
               + "\nEsos alumnos toman otro ramo en su lugar.\n\n"
               if lineas else "Ningún alumno los tenía juntos.\n\n"))


def texto_ausentes(ausentes: Mapping[str, int], n_simulaciones: object) -> str | None:
    """La línea que el original deja en el ``Logger``, o ``None`` si no hay ausentes.

    Las 20 claves pendientes con más veces (orden estable de mayor a menor), cada una
    con ``Math.round(veces / N_SIMULACIONES)``.

    Origen: Prediccion.gs › ejecutarPrediccion_ (l. 160-164)
    """
    if not ausentes:
        return None
    n = numero_js(n_simulaciones)
    top = sorted(ausentes.items(), key=lambda par: -par[1])[:20]
    return ("Claves pendientes que no están en la malla del alumno: "
            + ", ".join(f"{k} ({texto_js(redondear_js(dividir_js(v, n)))})" for k, v in top))


def texto_resumen(*, segundos: object, parametros: Mapping[str, Any], mallas: Mapping[str, Any],
                  alumnos: Mapping[str, Any], n_filas: int, n_filas_matriz: int, n_cols_matriz: int,
                  alts_fuera: Sequence[str], incompatibles: str) -> str:
    """El texto que devuelve ``ejecutarPrediccion_`` (se mostraba en un ``alert``).

    ``alumnos`` es lo que devuelve ``leer_alumnos``; ``incompatibles``, el párrafo de
    ``texto_incompatibles``. Los ingresos se filtran con ``Number(x) > 0`` y se redondean:
    con 0,3 el texto dice «ICI: 0» aunque no se simule ninguno.

    Origen: Prediccion.gs › ejecutarPrediccion_ (l. 166-191)
    """
    C = parametros
    ingresos = ordenar_claves(C["INGRESOS"])
    ok = [k for k, v in ingresos.items() if en_objeto(k, mallas) and numero_js(v) > 0]
    redondeados = [(k, redondear_js(numero_js(ingresos[k]))) for k in ok]
    total = 0.0
    for _, v in redondeados:
        total += v
    ingresos_txt = ", ".join(f"{k}: {texto_js(v)}" for k, v in redondeados)
    carreras = ", ".join(f"{k}: {texto_js(v)}" for k, v in alumnos["porCarrera"].items())
    sin = alumnos["sinCarrera"]
    return (
        f"Predicción lista en {texto_js(segundos)} s (semilla {texto_js(C['SEMILLA'])}).\n\n"
        + f"{len(alumnos['alumnos'])} alumnos"
        + (f" + {texto_js(total)} de primer año ({ingresos_txt})" if verdadero(total) else "")
        + f" × {texto_js(C['N_SIMULACIONES'])} réplicas = {n_filas} filas.\n"
        + f"Por carrera: {carreras}.\n"
        + (f"Sin carrera reconocida (quedan sin ramos): {', '.join(f'{k} ({texto_js(v)})' for k, v in sin.items())}.\n"
           if sin else "")
        + f"Matriz de co-ocurrencia: {n_filas_matriz} × {n_cols_matriz}.\n\n"
        + (f"Reemplazos HOM que no están en MALLAS (no se ofrecen): {', '.join(alts_fuera)}.\n\n"
           if alts_fuera else "")
        + incompatibles
        + "Recuerda regenerar la Fotografía y volver a correr evaluar_fo: "
        + "ambos usan la predicción anterior hasta que lo hagas."
    )
