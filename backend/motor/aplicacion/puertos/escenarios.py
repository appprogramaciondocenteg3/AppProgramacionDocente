"""Puertos de la sesión de trabajo: dónde viven los escenarios importados.

Lectura y escritura van en puertos separados (principio de segregación de interfaces): un caso
de uso que solo consulta no depende de poder escribir. En v1 los implementa
``app/sesion/memoria.py``, en memoria y sin base de datos.
"""

from typing import Protocol

from motor.aplicacion.escenario import Escenario
from motor.dominio.config import Config
from motor.dominio.modelo import DatosSemestre
from motor.dominio.simulacion import Simulacion


class LectorEscenarios(Protocol):
    """Consulta los escenarios de la sesión."""

    def cantidad(self) -> int:
        """Cuántos escenarios hay en la sesión."""
        ...

    def obtener(self, id_escenario: str) -> Escenario | None:
        """El escenario con ese id, en su versión vigente; ``None`` si no existe."""
        ...


class EscritorEscenarios(Protocol):
    """Guarda escenarios nuevos y reemplaza los existentes."""

    def agregar(self, datos: DatosSemestre, config: Config, simulacion: Simulacion) -> Escenario:
        """Guarda un escenario nuevo con un id nuevo y la versión 1."""
        ...

    def reemplazar(self, id_escenario: str, version_esperada: int, datos: DatosSemestre,
                   simulacion: Simulacion) -> Escenario:
        """Reemplaza los datos y la simulación, y sube la versión en 1.

        Lanza ``EscenarioNoEncontrado`` si no existe y ``ConflictoDeVersion`` si su versión vigente no
        es ``version_esperada`` (otro cambio llegó antes). En ambos casos no cambia nada.
        """
        ...
