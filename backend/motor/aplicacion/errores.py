"""Errores de los casos de uso. Los adaptadores HTTP los traducen a códigos de estado."""


class EscenarioNoEncontrado(LookupError):
    """No hay un escenario con ese id en la sesión (o se perdió al reiniciar el servidor)."""


class ConflictoDeVersion(RuntimeError):
    """El escenario cambió desde que se leyó: hay que volver a cargarlo antes de aplicar."""


class ClaseNoEncontrada(LookupError):
    """El paralelo no tiene clase en ese bloque."""
