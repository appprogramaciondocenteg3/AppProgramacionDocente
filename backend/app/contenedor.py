"""Composition root: el único lugar que conecta los adaptadores con los puertos.

Los casos de uso reciben sus dependencias por constructor. Para las pruebas se puede armar un
``Contenedor`` con adaptadores falsos y pasarlo a ``crear_app``.
"""

from dataclasses import dataclass

from app.sesion.memoria import RepositorioEscenariosEnMemoria
from motor.aplicacion.casos_uso.consultar_salud import ConsultarSalud
from motor.aplicacion.casos_uso.escenarios import (
    AplicarMovimiento,
    ConsultarEscenario,
    EvaluarMovimiento,
    Exportar,
    ImportarDatos,
    SugerirDestinos,
)
from motor.aplicacion.puertos.escenarios import EscritorEscenarios, LectorEscenarios


@dataclass
class Contenedor:
    lector: LectorEscenarios
    escritor: EscritorEscenarios

    @classmethod
    def en_memoria(cls) -> "Contenedor":
        """v1: un solo repositorio en memoria hace de lector y de escritor."""
        repositorio = RepositorioEscenariosEnMemoria()
        return cls(lector=repositorio, escritor=repositorio)

    @property
    def consultar_salud(self) -> ConsultarSalud:
        return ConsultarSalud(self.lector)

    @property
    def importar_datos(self) -> ImportarDatos:
        return ImportarDatos(self.escritor)

    @property
    def consultar_escenario(self) -> ConsultarEscenario:
        return ConsultarEscenario(self.lector)

    @property
    def evaluar_movimiento(self) -> EvaluarMovimiento:
        return EvaluarMovimiento(self.lector)

    @property
    def sugerir_destinos(self) -> SugerirDestinos:
        return SugerirDestinos(self.lector)

    @property
    def aplicar_movimiento(self) -> AplicarMovimiento:
        return AplicarMovimiento(self.lector, self.escritor)

    @property
    def exportar(self) -> Exportar:
        return Exportar(self.lector)
