"""Catálogo, modo de la normalización en todo el motor (Sesión RC1b, specs/modo-corregido-motor).

El modo viaja en la configuración del escenario (``modoNormalizacion``, ``siglasConGuion``;
ausentes = modo antiguo, que es la referencia de paridad). ``construir_catalogo`` la lee y,
fuera del modo antiguo, el catálogo registra con qué se armó (``catalogo["normalizacion"]``).
Quien tiene el catálogo lee el modo de ahí (``normalizacion_de``): así compara con el mismo
modo que produjo los ids. Quien solo tiene la configuración usa ``normalizacion_de_config``.
ARQUITECTURA A10: el modo antiguo sigue por defecto en cada función.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from motor.catalogo.normalizacion import (
    SIGLAS_CON_GUION,
    ParaleloInvalido,
    _modo,
    _partes_siglas,
    curso_desde_paralelo,
    es_externo,
    normalizar_curso,
    normalizar_paralelo,
    texto,
)

CLAVE_MODO = "modoNormalizacion"
CLAVE_SIGLAS = "siglasConGuion"
# Con ``True``, las celdas «RESERV…» (V-21) no son clases del catálogo (Sesión 13c). Ausente, como el original.
CLAVE_RESERVAS = "reservasComoBloqueo"

# /…/i de JS sin la bandera u: solo las letras ASCII cambian de caja.
_RESERVA = re.compile(r"RESERV", re.IGNORECASE | re.ASCII)


def es_reserva(celda: object) -> bool:
    """V-21: la celda Curso empieza por «RESERV» (sin distinguir mayúsculas)."""
    return _RESERVA.match(texto(celda)) is not None


@dataclass(frozen=True)
class Normalizacion:
    """Modo de la normalización, lista de siglas con guion y paralelos de servicio (``"v09"``).

    Cada método llama a la función de ``normalizacion.py`` con este modo. ``servicio`` solo
    cuenta en ``"v09"`` (``es_externo``); lo arma ``construir_catalogo``.
    """

    modo: str = "antiguo"
    siglas_con_guion: tuple[str, ...] = SIGLAS_CON_GUION
    servicio: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        _modo(self.modo)
        _partes_siglas(self.siglas_con_guion)  # texto o sigla sin guion → ValueError
        object.__setattr__(self, "siglas_con_guion", tuple(self.siglas_con_guion))
        if isinstance(self.servicio, str):
            raise ValueError("servicio es un conjunto de ids, no un texto")
        object.__setattr__(self, "servicio", frozenset(self.servicio))

    @property
    def es_antigua(self) -> bool:
        return self.modo == "antiguo"

    def paralelo(self, celda: object) -> str | None:
        """``normalizar_paralelo`` con este modo; en ``"v09"`` puede lanzar ``ParaleloInvalido``."""
        return normalizar_paralelo(celda, self.modo, self.siglas_con_guion)

    def paralelo_comparable(self, celda: object) -> str | None:
        """Como ``paralelo``, para comparar una celda con un id guardado: una celda inválida
        (``FIN100-1401`` en ``"v09"``) no es ningún paralelo y da ``None`` [PROP, RC1b]."""
        try:
            return self.paralelo(celda)
        except ParaleloInvalido:
            return None

    def curso(self, id_paralelo: str | None) -> str:
        """``curso_desde_paralelo`` con este modo."""
        return curso_desde_paralelo(id_paralelo, self.modo)

    def externo(self, id_paralelo: object) -> bool:
        """``es_externo`` con este modo y los paralelos de servicio del catálogo."""
        return es_externo(id_paralelo, self.modo, self.servicio)

    def curso_matricula(self, materia: object, asignaturas: Mapping[str, bool] | None, corregir: bool) -> str:
        """``normalizar_curso`` con este modo; en ``"v09"`` puede lanzar ``ParaleloInvalido``."""
        return normalizar_curso(materia, asignaturas, corregir, self.modo, self.siglas_con_guion)


NORMALIZACION_ANTIGUA = Normalizacion()


def normalizacion_de_config(config: Mapping[str, Any] | None) -> Normalizacion:
    """La normalización que pide la configuración: ``modoNormalizacion`` (``"antiguo"`` si falta)
    y ``siglasConGuion`` (``SIGLAS_CON_GUION`` si falta). Sin ``servicio``: lo arma el catálogo.
    Un modo desconocido o una lista mal escrita lanzan ``ValueError``."""
    if not isinstance(config, Mapping):
        return NORMALIZACION_ANTIGUA
    modo = config.get(CLAVE_MODO)
    modo = "antiguo" if modo is None else modo
    if _modo(modo) == "antiguo":
        return NORMALIZACION_ANTIGUA
    siglas = config.get(CLAVE_SIGLAS)
    return Normalizacion(modo, SIGLAS_CON_GUION if siglas is None else siglas)


def normalizacion_de(catalogo: Mapping[str, Any] | None) -> Normalizacion:
    """La normalización con que se armó el catálogo (``catalogo["normalizacion"]``); sin esa
    clave, la antigua."""
    dato = catalogo.get("normalizacion") if isinstance(catalogo, Mapping) else None
    if not isinstance(dato, Mapping):
        return NORMALIZACION_ANTIGUA
    return Normalizacion(dato["modo"], dato.get("siglasConGuion", SIGLAS_CON_GUION), dato.get("servicio", ()))


__all__ = ["CLAVE_MODO", "CLAVE_RESERVAS", "CLAVE_SIGLAS", "NORMALIZACION_ANTIGUA", "Normalizacion", "es_reserva",
           "normalizacion_de", "normalizacion_de_config"]
