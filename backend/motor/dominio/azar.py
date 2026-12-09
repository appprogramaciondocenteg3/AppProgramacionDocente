"""Números aleatorios con semilla, idénticos a los del código antiguo.

Todo lo aleatorio del motor pasa por aquí (nunca por ``random``): con la misma semilla, Python y
JavaScript producen la misma secuencia. Ver HANDOFF v2, «Requisitos de paridad Python ↔ JS».
"""

from collections.abc import Callable

_MASCARA = 0xFFFFFFFF
_DOS_A_LA_32 = 4294967296


def _imul(a: int, b: int) -> int:
    """``Math.imul`` de JS, con el resultado como patrón de 32 bits sin signo."""
    return (a * b) & _MASCARA


def mulberry32(semilla: int) -> Callable[[], float]:
    """Generador mulberry32: devuelve una función que da floats en [0, 1).

    Toda la aritmética se hace en 32 bits sin signo: un ``int32`` de JS y su versión sin signo tienen
    los mismos bits, y las operaciones (suma, xor, desplazamientos, ``Math.imul``) son congruentes
    módulo 2³².

    Origen: PF_Todo.gs › pfRandom_
    """
    a = semilla & _MASCARA  # semilla >>> 0

    def siguiente() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & _MASCARA
        t = a
        t = _imul(t ^ (t >> 15), t | 1)
        t ^= (t + _imul(t ^ (t >> 7), t | 61)) & _MASCARA
        return ((t ^ (t >> 14)) & _MASCARA) / _DOS_A_LA_32

    return siguiente


def barajar[T](lista: list[T], rnd: Callable[[], float]) -> list[T]:
    """Fisher-Yates en el lugar, desde el final; devuelve la misma lista.

    Origen: PF_Todo.gs › pfBarajar_
    """
    for i in range(len(lista) - 1, 0, -1):
        j = int(rnd() * (i + 1))  # Math.floor de un número no negativo
        lista[i], lista[j] = lista[j], lista[i]
    return lista
