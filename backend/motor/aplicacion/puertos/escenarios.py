"""Puertos de la sesión de trabajo: dónde viven los escenarios importados.

Lectura y escritura van en puertos separados (principio de segregación de interfaces): un caso
de uso que solo consulta no depende de poder escribir. En v1 los implementa
``app/sesion/memoria.py``, en memoria y sin base de datos.
"""

from typing import Protocol


class LectorEscenarios(Protocol):
    """Consulta los escenarios de la sesión."""

    def cantidad(self) -> int:
        """Cuántos escenarios hay en la sesión."""
        ...
