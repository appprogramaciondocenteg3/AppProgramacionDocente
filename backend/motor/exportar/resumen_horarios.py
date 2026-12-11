"""ResumenHorarios: el texto de las columnas CATEDRA…LABORATORIO de cada código (R-EXP-03).

HANDOFF §4.11; specs/diagnosticos-exportar/SPEC.md. Devuelve textos, no escribe la hoja:
``pfActualizarResumenHorarios`` y ``pfAvisarResumen_`` siguen «no migrar» (V-16: se
exporta lo útil).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import columnas_de_sala, columnas_replica, es_marca_a3, numero_columna, salas, texto
from motor.catalogo.grilla import celda

# Origen: PF_Todo.gs › PF_ORDEN_SALAS_RESUMEN (la columna Curso de cada sala, como en la fórmula).
ORDEN_SALAS_RESUMEN = ("D", "BG", "I", "N", "S", "BB", "X", "AC", "AH", "AM", "AW", "BL", "BQ", "BV",
                       "CA", "CF", "CK", "CP", "CU", "CZ", "DE", "DJ", "DO")


def columnas_resumen(datos: Sequence[Any], config: Mapping[str, Any] | None = None) -> list[int]:
    """Columnas de sala (0-based) en el orden de la fórmula antigua; las nuevas al final; sin
    las réplicas.

    Origen: PF_Todo.gs › pfColumnasResumen_
    """
    todas = columnas_de_sala(datos)
    replicas = columnas_replica(datos, config)["replica"]
    orden = [c for c in (numero_columna(x) - 1 for x in ORDEN_SALAS_RESUMEN) if c in todas]
    for c in todas:
        if c not in orden and c not in replicas:
            orden.append(c)
    return [c for c in orden if c not in replicas]


def textos_resumen(datos: Sequence[Any], codigos: Sequence[Any], actividades: Sequence[Any],
                   config: Mapping[str, Any] | None = None) -> list[list[str]]:
    """Matriz ``[código][actividad]`` de textos: «Lu 5 - 6 (IBC 2-6)», una línea por clase,
    en orden de fila y, dentro de la fila, de ``columnas_resumen``. Una clase que pide A3
    sale como «sala/A3». Código y actividad sin distinguir mayúsculas.

    Origen: PF_Todo.gs › pfTextosResumen_
    """
    columnas = columnas_resumen(datos, config)
    nombre_sala = {s["columna"]: s["nombre"] for s in salas(datos, columnas)}
    indice: dict[str, list[str]] = {}
    for f in range(len(datos)):
        fila = datos[f] or []
        for c in columnas:
            curso = texto(celda(fila, c)).upper()
            if not curso:
                continue
            clave = curso + "|" + texto(celda(fila, c + 1)).upper()
            sala = texto(celda(fila, c + 3))
            if es_marca_a3(sala):
                sala = (nombre_sala.get(c) or "") + "/A3"
            indice.setdefault(clave, []).append(texto(celda(fila, 0)) + " (" + sala + ")")
    return [["\n".join(indice[k]) if (k := texto(cod).upper() + "|" + texto(a).upper()) in indice else ""
             for a in actividades] for cod in codigos]


__all__ = ["ORDEN_SALAS_RESUMEN", "columnas_resumen", "textos_resumen"]
