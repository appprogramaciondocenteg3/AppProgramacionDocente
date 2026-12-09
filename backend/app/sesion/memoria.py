"""Repositorio de escenarios en memoria del proceso.

v1 no tiene base de datos (confirmado por Ignacio, bitácora 07-12-2026): todo lo que se guarda
aquí se pierde al reiniciar el servidor. El trabajo se conserva exportando el horario.
"""


class RepositorioEscenariosEnMemoria:
    """Implementa ``LectorEscenarios`` (y, en la etapa D, ``EscritorEscenarios``)."""

    def __init__(self) -> None:
        self._escenarios: dict[str, object] = {}

    def cantidad(self) -> int:
        return len(self._escenarios)
