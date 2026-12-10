"""Catálogo, salas: nombre, capacidad y marcas de cada sala, y salas réplica.

HANDOFF §4.1 R-CAT-04, §4.6, §10 B-08, B-09, B-19. Antes destinadas a ``cambios.py``;
pasan aquí porque la construcción del catálogo las necesita (SPEC catalogo-grilla).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any, TypedDict

from motor.catalogo.grilla import Grilla, celda, columnas_de_sala, fila_de
from motor.catalogo.normalizacion import texto
from motor.config import config_por_defecto
from motor.formato import ESPACIO_JS, colapsar_espacios_js
from motor.objeto_js import ordenar_claves, pares_for_in

# /^cap[a-z]*\.?\s*:?\s*(\d+)/i de JS: [a-z] con /i y \d son solo ASCII.
_CAPACIDAD = re.compile(r"[cC][aA][pP][a-zA-Z]*\.?" + ESPACIO_JS + "*:?" + ESPACIO_JS + "*([0-9]+)")
# /^A3\b/i de JS: \b es solo ASCII (letra, dígito o _).
_A3 = re.compile(r"[aA]3(?![A-Za-z0-9_])")
_MAX_EXACTO = 2**53


class Sala(TypedDict):
    columna: int
    nombre: str
    capacidad: int | float | None
    marcas: list[str]
    genesis: bool


def _numero(digitos: str) -> int | float:
    """``Number("0080")`` → 80; más allá de 2^53, el flotante de JS."""
    n = float(digitos)
    return int(n) if n <= _MAX_EXACTO else n


def salas(datos: Grilla, columnas: Sequence[int]) -> list[Sala]:
    """Nombre, capacidad y marcas de cada sala, leídos de la fila 1.

    En las 5 celdas de la sala: la primera que dice ``capac: 41`` (``capc``, ``cap.``…)
    da la capacidad; la primera otra, el nombre; las demás son marcas en mayúsculas
    (``GENESIS``). Sin nombre, se toma el primer texto de la columna Sala que no pida
    A3; si no hay, ``Sala k``.

    Origen: PF_Todo.gs › pfSalas_
    """
    fila1 = fila_de(datos, 0)
    resultado: list[Sala] = []
    for k, c in enumerate(columnas):
        nombre = ""
        capacidad: int | float | None = None
        marcas: list[str] = []
        for d in range(5):
            t = texto(celda(fila1, c + d))
            if not t:
                continue
            m = _CAPACIDAD.match(t)
            if m:
                if capacidad is None:
                    capacidad = _numero(m.group(1))
            elif not nombre:
                nombre = t
            else:
                marcas.append(t.upper())
        i = 2
        while i < len(datos) and not nombre:
            t3 = texto(celda(fila_de(datos, i), c + 3))
            if not es_marca_a3(t3):
                nombre = t3
            i += 1
        resultado.append({
            "columna": c,
            "nombre": nombre or f"Sala {k + 1}",
            "capacidad": capacidad,
            "marcas": marcas,
            "genesis": "GENESIS" in marcas,
        })
    return resultado


def es_marca_a3(t: object) -> bool:
    """¿La celda Sala pide la sala especial A3? Un asterisco, o empieza con ``A3`` (``A30`` no).

    Origen: PF_Todo.gs › pfEsMarcaA3_
    """
    s = texto(t)
    return "*" in s or _A3.match(s) is not None


def _clave_sala(nombre: object) -> str:
    return colapsar_espacios_js(texto(nombre).upper())


def columnas_replica(datos: Grilla, config: Mapping[str, Any] | None = None) -> dict[str, dict[int, int]]:
    """Columnas de las salas réplica: ``{"replica": {col_réplica: col_real}, "real": {…}}``.

    Cruza ``salasReplica`` con los nombres de ``salas`` sin importar mayúsculas ni
    espacios. Un par con alguna sala inexistente se ignora sin aviso [OBS, R-CAT-04].
    Claves ascendentes, como en JS.

    Origen: PF_Todo.gs › pfColumnasReplica_
    """
    cfg = config if config is not None else config_por_defecto()
    mapa = cfg.get("salasReplica") or {}
    por_nombre: dict[str, int] = {}
    for s in salas(datos, columnas_de_sala(datos)):
        por_nombre[_clave_sala(s["nombre"])] = s["columna"]
    replica: dict[int, int] = {}
    real: dict[int, int] = {}
    # Si salasReplica no es un objeto, for…in recorre los índices de una lista o un
    # texto, y nada en un número o un bool (segunda revisión de la Sesión 5, H5).
    for r, valor in pares_for_in(mapa):
        cr = por_nombre.get(_clave_sala(r))
        cl = por_nombre.get(_clave_sala(valor))
        if cr is None or cl is None:
            continue
        replica[cr] = cl
        real[cl] = cr
    return {"replica": ordenar_claves(replica), "real": ordenar_claves(real)}
