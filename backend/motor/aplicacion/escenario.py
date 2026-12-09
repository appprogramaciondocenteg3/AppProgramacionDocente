"""El escenario de trabajo de una sesión: los datos importados, su configuración y su simulación vigente."""

from dataclasses import dataclass

from motor.dominio.config import Config
from motor.dominio.modelo import DatosSemestre
from motor.dominio.simulacion import Simulacion


@dataclass(frozen=True)
class Escenario:
    id: str
    version: int  # sube con cada cambio aplicado; sirve para detectar cambios simultáneos (409)
    datos: DatosSemestre
    config: Config
    simulacion: Simulacion
