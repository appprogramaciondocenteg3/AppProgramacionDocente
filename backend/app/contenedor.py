"""Composition root: el único lugar que conecta los adaptadores con los puertos.

Los casos de uso reciben sus dependencias por constructor. Para las pruebas se puede armar un
``Contenedor`` con adaptadores falsos y pasarlo a ``crear_app``.
"""

from dataclasses import dataclass, field

from app.sesion.memoria import RepositorioEscenariosEnMemoria
from motor.aplicacion.casos_uso.consultar_salud import ConsultarSalud
from motor.aplicacion.puertos.escenarios import LectorEscenarios


@dataclass
class Contenedor:
    escenarios: LectorEscenarios = field(default_factory=RepositorioEscenariosEnMemoria)

    @property
    def consultar_salud(self) -> ConsultarSalud:
        return ConsultarSalud(self.escenarios)
