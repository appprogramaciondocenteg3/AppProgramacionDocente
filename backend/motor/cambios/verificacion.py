"""Verificación de un destino con lo que pidió la pantalla de mover, y la estimación por bloque de
agregar (Sesión 13e2, specs/consultas-mover).

Solo agrega: ``simular_destino``, ``repartir_de_nuevo`` y ``estimar_agregar`` no cambian.
``verificar_destino`` da las mismas cifras que ``simular_destino(clases=…)`` y además cuántos
alumnos cambian de paralelo, sin repartir dos veces.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from motor.cambios.grilla import copiar_grilla, fila_de_bloque
from motor.cambios.mover import mover_juntas
from motor.cambios.simulacion import _unir, estimar_agregar, simulacion_completa
from motor.catalogo.grilla import Grilla


def contar_cambian(nueva: Sequence[Any], actual: Sequence[Any]) -> int:
    """Alumnos simulados de ``nueva`` cuya lista de paralelos no es la de ``actual``.

    La regla de ``repartir_de_nuevo`` (``cambian``): se compara ``join(",")``, con ``|| []`` en los
    huecos, hasta el largo de ``nueva``.
    """
    cambian = 0
    for i, lista in enumerate(nueva):
        vieja = actual[i] if i < len(actual) else None
        if _unir(lista) != _unir(vieja):
            cambian += 1
    return cambian


def verificar_destino(grilla: Grilla, clases: Sequence[Mapping[str, Any]], paralelo: object, id_destino: object,
                      prediccion: Sequence[Any], config: Mapping[str, Any], busqueda_local: object, replicas: object,
                      fotografia_actual: Sequence[Any],
                      nombres_sala: Mapping[int, str] | None = None,
                      antes: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """``simular_destino(clases=clases)`` («repartir de nuevo a todos») con dos cifras más:

    - ``cambian``: alumnos simulados cuya lista cambia respecto de ``fotografia_actual`` (la
      fotografía vigente). Es lo que guarda después el Cambio de ``mover_clase`` en ``reubicados``.
    - ``deltaChoques``: ``despues.choques − antes.choques`` (los dos ya divididos por R).

    ``clases``: las de ``validar_mover``/``validar_simulacion`` (modo ``"v07"``), con su sala.

    ``antes`` (Sesión Rendimiento, como en ``simular_destino``): el resumen de
    ``simulacion_completa`` de esta misma ``grilla``, con la misma predicción y configuración, si
    quien llama ya lo tiene; así se reparte una vez y no dos. Sin él, se calcula.
    """
    if antes is None:
        antes = simulacion_completa(grilla, prediccion, config, busqueda_local, replicas)["resumen"]
    copia = copiar_grilla(grilla)
    movida, _, _ = mover_juntas(copia, clases, fila_de_bloque(copia, id_destino), paralelo, config, nombres_sala)
    sim = simulacion_completa(movida, prediccion, config, busqueda_local, replicas)
    despues = sim["resumen"]
    return {"antes": antes, "despues": despues, "delta": despues["alumnosConChoque"] - antes["alumnosConChoque"],
            "deltaVentanas": despues["ventanasPorAlumno"] - antes["ventanasPorAlumno"],
            "deltaDesbalance": despues["desbalance"] - antes["desbalance"],
            "deltaChoques": despues["choques"] - antes["choques"],
            "cambian": contar_cambian(sim["fotografia"], fotografia_actual)}


def estimar_por_bloque(contexto: Mapping[str, Any], paralelo: str, bloques: Iterable[int],
                       replicas: object) -> list[dict[str, Any]]:
    """``estimar_agregar`` en cada bloque: ``[{bloque, alumnos}]`` en el orden de ``bloques``, en
    alumnos por semestre (÷ R) (R-ASG-03)."""
    return [{"bloque": b, "alumnos": estimar_agregar(contexto, paralelo, b, replicas)} for b in bloques]


__all__ = ["contar_cambian", "estimar_por_bloque", "verificar_destino"]
