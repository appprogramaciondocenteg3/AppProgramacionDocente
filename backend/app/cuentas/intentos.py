"""El tope de intentos fallidos: la dirección de la app es pública. Vive en memoria [PROP]."""

from __future__ import annotations

import math
import threading
from collections.abc import Callable

from app.cuentas.modelo import ErrorCuenta

VENTANA = 15 * 60  # segundos
POR_CORREO, POR_ORIGEN = 5, 30


class Intentos:
    def __init__(self, reloj: Callable[[], float]) -> None:
        self._reloj = reloj
        self._candado = threading.Lock()
        self._fallos: dict[tuple[str, str], list[float]] = {}

    def anotar(self, correo: str, origen: str) -> Callable[[], None]:
        """Cuenta el intento **antes** de comprobar la contraseña, para que muchos a la vez no pasen el
        tope. 429 si ya se alcanzó. Devuelve lo que se llama si la contraseña era la correcta."""
        t = self._reloj()
        por_correo, por_origen = ("correo", correo), ("origen", origen)
        with self._candado:
            vigentes = {k: [x for x in v if x > t - VENTANA] for k, v in self._fallos.items()}
            self._fallos = {k: v for k, v in vigentes.items() if v}
            for clave, tope in ((por_correo, POR_CORREO), (por_origen, POR_ORIGEN)):
                previos = self._fallos.get(clave, [])
                if len(previos) >= tope:
                    segundos = max(1, math.ceil(previos[-tope] + VENTANA - t))
                    raise ErrorCuenta(429, "demasiados_intentos", "Demasiados intentos fallidos. Vuelve a probar en "
                                      f"{math.ceil(segundos / 60)} min.", segundos=segundos)
            for clave in (por_correo, por_origen):
                self._fallos.setdefault(clave, []).append(t)

        def acierto() -> None:
            with self._candado:
                self._fallos.pop(por_correo, None)
                if t in self._fallos.get(por_origen, []):
                    self._fallos[por_origen].remove(t)

        return acierto
