"""Consultas para la pantalla de mover (Sesión 13e2, specs/consultas-mover): cuántos alumnos con
choque quedarían en cada destino y los alumnos en común de un paralelo con cada otro.

Solo agrega: no cambia nada de lo portado. Las cifras están en alumnos simulados (sin dividir por R).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from motor.movimientos.estado import sin_prototipo
from motor.objeto_js import clave_js, indice_js, verdadero


def alumnos_con_choque(estado: Mapping[str, Any]) -> int | float:
    """Alumnos simulados con al menos un choque: ``conCarga − histChoques[0]``.

    Es la cuenta de ``resumen.cifras.armar_resumen`` (``alumnosConChoque``) antes de dividir por R.
    """
    sin_choque = indice_js(estado["histChoques"], 0)
    return estado["conCarga"] - (sin_choque if verdadero(sin_choque) else 0)


def con_quedarian(sugerencias: Sequence[Mapping[str, Any]], ahora: int | float) -> list[dict[str, Any]]:
    """Cada sugerencia con ``alumnosConChoqueDespues`` = ``ahora + deltaAlumnosConChoque`` al final.

    ``ahora`` es ``alumnos_con_choque`` del mismo estado con el que se calcularon las sugerencias.
    No modifica las sugerencias recibidas.
    """
    return [dict(s, alumnosConChoqueDespues=ahora + s["deltaAlumnosConChoque"]) for s in sugerencias]


def alumnos_en_comun(indice: Mapping[str, Sequence[int]], paralelos: Sequence[str],
                     paralelo: str) -> dict[str, int]:
    """Por cada otro paralelo, cuántos de sus alumnos (con repetición, como el índice) también toman
    ``paralelo``. Solo los que tienen alguno, en el orden de ``paralelos`` (``catalogo.paralelos``).

    Son los que chocarían si la clase de ``paralelo`` cae en el bloque del otro.

    Origen: PF_App.html › elegirClase (el cálculo de ``mov.comunes``, sin la interfaz)
    """
    k = clave_js(paralelo)
    sin_prototipo(indice, k, "paralelo")
    suyos = set(indice.get(k) or [])
    comunes: dict[str, int] = {}
    for q in paralelos:
        if q == paralelo:
            continue
        kq = clave_js(q)
        sin_prototipo(indice, kq, "paralelo")
        n = sum(1 for a in indice.get(kq) or [] if a in suyos)
        if n:
            comunes[q] = n
    return comunes


__all__ = ["alumnos_con_choque", "alumnos_en_comun", "con_quedarian"]
