"""Modo de las ventanas (Sesión RC3, V-23, specs/ventanas-corregidas).

- ``"antiguo"`` (por defecto): el comportamiento observado, referencia de paridad (G-02,
  G-08). Un traslape suma 7 ventanas y una ventana ideal inválida se reemplaza por 4 en
  las ventanas del alumno (y se usa tal cual en la FO).
- ``"v23"`` [CONF Ignacio 2026-12-14]: las clases en el mismo bloque cuentan como choque y
  no como ventana (el traslape suma 0), y la ventana ideal tiene que ser al menos 1: si
  no, ``VentanaIdealInvalida``.

El modo viaja en la configuración (``config["modoVentanas"]``; ausente o ``None`` =
antiguo, fuera de ``config_por_defecto()``). Quien tiene la configuración lo lee con
``modo_ventanas_de_config``, que en ``"v23"`` también valida la ventana ideal; quien no la
tiene lo recibe como ``modo_ventanas=``.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping
from typing import Any

CLAVE_MODO_VENTANAS = "modoVentanas"
VENTANAS_ANTIGUO = "antiguo"
VENTANAS_V23 = "v23"
MODOS_VENTANAS = (VENTANAS_ANTIGUO, VENTANAS_V23)


class VentanaIdealInvalida(ValueError):
    """La ventana ideal no es un número de al menos 1 (V-23, modo ``"v23"``)."""


def comprobar_modo(modo: object) -> str:
    """El modo tal cual si es uno de ``MODOS_VENTANAS``; si no, ``ValueError``."""
    if modo not in MODOS_VENTANAS:
        raise ValueError(f"modo de ventanas desconocido: {modo!r} (se espera uno de {MODOS_VENTANAS})")
    return modo  # type: ignore[return-value]


def validar_ventana_ideal(ventana_ideal: object) -> float:
    """La ventana ideal si es un número finito de al menos 1; si no, ``VentanaIdealInvalida``.

    [PROP] Un número de Python (``int`` o ``float``), no un texto ni un ``bool``; se aceptan
    decimales (2,5). Vacío (``None``, ``""``), 0, negativos, 0,5, ``NaN`` e ∞ no se aceptan.
    """
    if isinstance(ventana_ideal, bool) or not isinstance(ventana_ideal, numbers.Real):
        raise VentanaIdealInvalida(f"la ventana ideal tiene que ser un número de al menos 1: {ventana_ideal!r}")
    if not math.isfinite(ventana_ideal) or ventana_ideal < 1:
        raise VentanaIdealInvalida(f"la ventana ideal tiene que ser un número de al menos 1: {ventana_ideal!r}")
    return ventana_ideal  # type: ignore[return-value]


def modo_ventanas_de_config(config: Mapping[str, Any] | None) -> str:
    """``config["modoVentanas"]`` (ausente, ``None`` o sin configuración: ``"antiguo"``).

    En ``"v23"`` valida además ``config["ventanaIdeal"]`` (``VentanaIdealInvalida``), así el
    error sale al empezar y no a mitad de un cálculo. Un modo desconocido: ``ValueError``.
    """
    if not config:
        return VENTANAS_ANTIGUO
    modo = config.get(CLAVE_MODO_VENTANAS)
    if modo is None:
        return VENTANAS_ANTIGUO
    comprobar_modo(modo)
    if modo == VENTANAS_V23:
        validar_ventana_ideal(config.get("ventanaIdeal"))
    return modo
