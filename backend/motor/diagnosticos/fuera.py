"""Cursos de la grilla que no están en la planilla (R-DIA-07) y reservas como bloqueo de sala (V-21).

HANDOFF §4.9; specs/diagnosticos-exportar/SPEC.md. El modo ``"antiguo"`` (por defecto)
reproduce el original; el modo ``"v21"`` aplica lo confirmado por Ignacio (2026-12-10 y
2026-12-14): todo texto que empieza por «RESERV» es un bloqueo de sala, no una excluida
(specs/reservas-bloqueo/SPEC.md, Sesión RC4).
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from typing import Any

from motor.catalogo import columnas_de_sala, texto
from motor.catalogo.grilla import celda
from motor.cambios.grilla import fila_js, id_bloque_de_fila
from motor.diagnosticos.comun import es_prestacion
from motor.objeto_js import PROTOTIPO, ordenar_claves, verdadero

MODOS_FUERA = ("antiguo", "v21")
BLOQUEOS_DE_SALA = "Bloqueos de sala"
MOTIVO_RESERVA = "reserva"  # el de ``grupos_de_bloqueos``; las excluidas traen "asignatura" o "paralelo"

# /…/i de JS sin la bandera u: solo las letras ASCII cambian de caja.
_XX = re.compile(r"-XX\Z")
_OII = re.compile(r"OII")
_RESERVA_O_PEDIDA = re.compile(r"^RESERV|PEDIDA", re.IGNORECASE | re.ASCII)
_RESERVA = re.compile(r"RESERV", re.IGNORECASE | re.ASCII)


def _modo(modo: str) -> None:
    if modo not in MODOS_FUERA:
        raise ValueError(f"modo desconocido: {modo!r} (se espera uno de {MODOS_FUERA})")


def es_bloqueo(texto_celda: str) -> bool:
    """V-21 (modo ``"v21"``): la celda Curso empieza por «RESERV» (sin distinguir mayúsculas)."""
    return _RESERVA.match(texto_celda) is not None


def fuera_de_planilla(catalogo: Mapping[str, Any], grilla: Sequence[Any], modo: str = "antiguo") -> dict[str, Any]:
    """Las excluidas del catálogo agrupadas por el texto de su celda Curso:
    ``{texto: {texto, motivo, curso, celdas: [{fila, columna, bloque}]}}`` (claves en el
    orden de JS). Las celdas vacías no cuentan. En modo ``"v21"`` no están los bloqueos de
    sala (``bloqueos_de_sala``).

    Origen: PF_App.html › fueraDePlanilla
    """
    _modo(modo)
    grupos: dict[str, dict[str, Any]] = {}
    for e in catalogo.get("excluidas") or []:
        t = texto(celda(fila_js(grilla, e["fila"]) or [], e["columna"]))
        if not t:
            continue
        if modo == "v21" and es_bloqueo(t):
            continue
        if t not in grupos and t in PROTOTIPO:
            raise NotImplementedError(f"texto {t!r}: clave de Object.prototype")
        g = grupos.setdefault(t, {"texto": t, "motivo": e["motivo"], "curso": e["curso"], "celdas": []})
        g["celdas"].append({"fila": e["fila"], "columna": e["columna"], "bloque": e["bloque"]})
    return ordenar_claves(grupos)


def tipo_fuera(g: Mapping[str, Any], config: Mapping[str, Any] | None, modo: str = "antiguo") -> str:
    """En cuál de los 5 grupos va: «Paralelos que no están en CursosYProfes», «Servicio con
    otra numeración que CursosYProfes», «Optativos», «Asignaturas que no están en …» o
    «Reservas y textos sueltos». En modo ``"v21"``, lo que empieza por «RESERV» es
    «Bloqueos de sala»; «PEDIDA» y los textos sueltos siguen como antes.

    Origen: PF_App.html › tipoFuera
    """
    _modo(modo)
    t = g["texto"]
    if modo == "v21" and es_bloqueo(t):
        return BLOQUEOS_DE_SALA
    if g["motivo"] == "paralelo":
        if _XX.search(t) or es_prestacion(config, g["curso"]):
            return "Servicio con otra numeración que CursosYProfes"
        return "Optativos" if _OII.match(t) else "Paralelos que no están en CursosYProfes"
    if _RESERVA_O_PEDIDA.search(t):
        return "Reservas y textos sueltos"
    hoja = (config or {}).get("hojaAsignaturasUsada")
    return "Asignaturas que no están en " + (hoja if verdadero(hoja) else "Asignaturas")


def _celdas_de_bloqueo(grilla: Sequence[Any], columnas: Sequence[int]) -> Iterator[tuple[int, int, Any, str]]:
    """``(fila, columna, bloque, texto)`` de cada reserva, por fila y después por columna.

    Lee la grilla y no las excluidas: «RESERV» solo (B-04), o cualquier reserva sin hoja de
    asignaturas, no está entre ellas y también bloquea la sala (Sesión RC4).
    """
    for i in range(1, len(grilla)):
        bloque = id_bloque_de_fila(grilla[i])
        if bloque == -1:
            continue
        for c in columnas:
            t = texto(celda(grilla[i] or [], c))
            if es_bloqueo(t):
                yield i, c, bloque, t


def bloqueos_de_sala(catalogo: Mapping[str, Any], grilla: Sequence[Any],
                     salas_info: Mapping[int, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """V-21 [CONF Ignacio 2026-12-14]: cada celda «RESERV…» ocupa su sala en su bloque.

    ``[{fila, columna, bloque, sala, texto}]``; ``sala`` es el nombre de ``salas_info`` (el de
    la grilla cargada). La sala ya cuenta como ocupada en ``cambios.salas_libres`` porque la
    celda Curso no está vacía.
    """
    return [{"fila": f, "columna": c, "bloque": b, "sala": salas_info.get(c, {}).get("nombre", ""), "texto": t}
            for f, c, b, t in _celdas_de_bloqueo(grilla, catalogo["columnasDeSala"])]


def grupos_de_bloqueos(grilla: Sequence[Any]) -> dict[str, dict[str, Any]]:
    """Las reservas agrupadas por su texto, con la forma de ``fuera_de_planilla`` y
    ``motivo`` ``"reserva"``: lo que recibe ``cambios.eliminar_varios`` para borrarlas en lote
    (V-21, Sesión RC4). Nunca comparte claves con ``fuera_de_planilla(…, "v21")``."""
    grupos: dict[str, dict[str, Any]] = {}
    for f, c, b, t in _celdas_de_bloqueo(grilla, columnas_de_sala(grilla)):
        g = grupos.setdefault(t, {"texto": t, "motivo": MOTIVO_RESERVA, "curso": "", "celdas": []})
        g["celdas"].append({"fila": f, "columna": c, "bloque": b})
    return grupos


__all__ = ["BLOQUEOS_DE_SALA", "MODOS_FUERA", "MOTIVO_RESERVA", "bloqueos_de_sala", "es_bloqueo", "fuera_de_planilla",
           "grupos_de_bloqueos", "tipo_fuera"]
