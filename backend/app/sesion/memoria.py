"""Repositorio de escenarios en memoria del proceso.

v1 no tiene base de datos (confirmado por Ignacio, bitácora 07-12-2026): todo lo que se guarda
aquí se pierde al reiniciar el servidor. El trabajo se conserva exportando el horario.
"""

import threading
import uuid
from dataclasses import replace

from motor.aplicacion.errores import ConflictoDeVersion, EscenarioNoEncontrado
from motor.aplicacion.escenario import Escenario
from motor.dominio.config import Config
from motor.dominio.modelo import DatosSemestre
from motor.dominio.simulacion import Simulacion


class RepositorioEscenariosEnMemoria:
    """Implementa ``LectorEscenarios`` y ``EscritorEscenarios``. Seguro con varios hilos (un candado)."""

    def __init__(self) -> None:
        self._escenarios: dict[str, Escenario] = {}
        self._candado = threading.Lock()

    def cantidad(self) -> int:
        with self._candado:
            return len(self._escenarios)

    def obtener(self, id_escenario: str) -> Escenario | None:
        with self._candado:
            return self._escenarios.get(id_escenario)

    def agregar(self, datos: DatosSemestre, config: Config, simulacion: Simulacion) -> Escenario:
        escenario = Escenario(uuid.uuid4().hex, 1, datos, config, simulacion)
        with self._candado:
            self._escenarios[escenario.id] = escenario
        return escenario

    def reemplazar(self, id_escenario: str, version_esperada: int, datos: DatosSemestre,
                   simulacion: Simulacion) -> Escenario:
        with self._candado:
            actual = self._escenarios.get(id_escenario)
            if actual is None:
                raise EscenarioNoEncontrado(id_escenario)
            if actual.version != version_esperada:
                raise ConflictoDeVersion(f"El horario va en la versión {actual.version}, no en la {version_esperada}.")
            nuevo = replace(actual, version=actual.version + 1, datos=datos, simulacion=simulacion)
            self._escenarios[id_escenario] = nuevo
            return nuevo
