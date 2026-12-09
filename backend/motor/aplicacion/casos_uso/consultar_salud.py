"""Caso de uso: estado del servicio. Recorre las tres capas (puerto de sesión y dominio)."""

from dataclasses import dataclass

from motor.aplicacion.puertos.escenarios import LectorEscenarios
from motor.dominio import semana


@dataclass(frozen=True)
class EstadoSalud:
    escenarios_en_memoria: int
    bloques_por_semana: int


class ConsultarSalud:
    def __init__(self, escenarios: LectorEscenarios) -> None:
        self._escenarios = escenarios

    def ejecutar(self) -> EstadoSalud:
        return EstadoSalud(
            escenarios_en_memoria=self._escenarios.cantidad(),
            bloques_por_semana=semana.TOTAL_BLOQUES,
        )
