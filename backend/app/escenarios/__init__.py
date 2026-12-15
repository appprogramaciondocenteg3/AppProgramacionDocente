"""El escenario: lo importado, su configuración, la predicción y la fotografía, por id.

HANDOFF §9.2 y §9.4; specs/escenario/SPEC.md (Sesión 13b). ``modelo`` (datos y JSON),
``almacen`` (carpeta y memoria), ``servicio`` (operaciones sobre el motor) y ``rutas`` (HTTP).
"""

from app.escenarios.almacen import Almacen
from app.escenarios.modelo import Escenario
from app.escenarios.rutas import instalar

__all__ = ["Almacen", "Escenario", "instalar"]
