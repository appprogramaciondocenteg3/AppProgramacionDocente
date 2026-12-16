"""Ocupación de salas: qué hay en cada sala y bloque (V-16), con las reservas (V-21).

Sesión RC4; specs/reservas-bloqueo/SPEC.md. El código antiguo no tiene esta exportación: el
formato es [PROP]. Que una reserva salga como «Reservada» es [CONF Ignacio 2026-12-14].
Devuelve filas de texto; el archivo (XLSX, CSV) es de la API.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from motor.cambios.grilla import id_bloque_de_fila
from motor.catalogo import columnas_replica, texto
from motor.catalogo.grilla import celda
from motor.constantes import etiqueta_bloque
from motor.diagnosticos.comun import es_a3_celda
from motor.diagnosticos.fuera import es_bloqueo
from motor.movimientos.analisis import NOMBRE_ACTIVIDAD
from motor.objeto_js import verdadero

RESERVADA = "Reservada"


def ocupacion_de_salas(grilla: Sequence[Any], catalogo: Mapping[str, Any], salas_info: Mapping[int, Mapping[str, Any]],
                       config: Mapping[str, Any] | None) -> dict[str, Any]:
    """La semana por sala: ``{encabezado: ["Bloque", sala, …], filas}``, una fila por bloque de
    la grilla, en orden, y una columna por sala.

    Cada celda: «ICI1241-01 cátedra» (y « · A3» si la pide), «Reservada» (V-21), el texto
    original si hay otra cosa (clave protegida, «PEDIDA…», excluidas) o vacía si la sala está
    libre, con el criterio de ``cambios.salas_libres``. Un bloque en dos filas de la grilla
    junta las dos, una línea por contenido distinto. Una sala réplica no sale, como en
    ResumenHorarios, salvo que tenga algo que no sea copia de su sala real.
    """
    entradas = {(e["fila"], e["columna"]): e for e in catalogo["entradas"]}
    filas_de: dict[int, list[int]] = {}
    for i in range(1, len(grilla)):
        bloque = id_bloque_de_fila(grilla[i])
        if isinstance(bloque, int) and bloque >= 0:
            filas_de.setdefault(bloque, []).append(i)

    def curso(f: int, c: int) -> str:
        return texto(celda(grilla[f] or [], c))

    def contenido(f: int, c: int) -> str:
        t = curso(f, c)
        if es_bloqueo(t):
            return RESERVADA
        e = entradas.get((f, c))
        if e is None:
            return t
        act = e["actividad"]
        nombre = (NOMBRE_ACTIVIDAD.get(act) or act).lower()
        return e["paralelo"] + (" " + nombre if nombre else "") + (" · A3" if es_a3_celda(grilla, f, c) else "")

    def es_copia(f: int, c: int, real: int) -> bool:
        t, r = curso(f, c), curso(f, real)
        return (not t or t == r or (es_bloqueo(t) and es_bloqueo(r))
                or verdadero(entradas.get((f, c), {}).get("replica")))

    replicas = columnas_replica(grilla, config)["replica"]
    columnas = [c for c in catalogo["columnasDeSala"] if c not in replicas
                or not all(es_copia(f, c, replicas[c]) for fs in filas_de.values() for f in fs)]
    filas = []
    for bloque in sorted(filas_de):
        fila = [etiqueta_bloque(bloque)]
        for c in columnas:
            lineas = dict.fromkeys(contenido(f, c) for f in filas_de[bloque])  # sin repetir, en orden
            fila.append("\n".join(x for x in lineas if x))
        filas.append(fila)
    return {"encabezado": ["Bloque"] + [texto(salas_info.get(c, {}).get("nombre")) for c in columnas], "filas": filas}


__all__ = ["RESERVADA", "ocupacion_de_salas"]
