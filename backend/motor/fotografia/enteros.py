"""Vía rápida de la mejora local para conteos que son enteros (Sesión Rendimiento).

``metricas.ventana_dia`` y ``ventana_de_conteos`` aceptan cualquier valor de JS en cada casilla
(``None``, decimales, textos), y por eso comprueban tipos en cada lectura. En la fotografía y en
los movimientos los conteos son siempre ``int`` (``ceros`` más sumas de ±1): aquí se calcula lo
mismo con esa suposición, y ante cualquier casilla que no sea ``int`` (ni ``bool``) se usa la
función general. Mismos resultados, en el mismo tipo (``int``): specs/rendimiento/SPEC.md.
"""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping, MutableSequence, Sequence
from typing import Any

from motor.catalogo import sumar_bloques, sumar_ocupacion
from motor.constantes import BLOQUES_POR_DIA, TOTAL_BLOQUES
from motor.fotografia.lectura import _bloques, _identicos, _indice_conteo, _ranura
from motor.metricas import VENTANAS_V23, penalizar_ventana, umbral_ventana, ventana_dia
from motor.metricas.modo import comprobar_modo
from motor.objeto_js import clave_js, leer, verdadero

_DIAS = tuple(range(0, TOTAL_BLOQUES, BLOQUES_POR_DIA))
_GENERAL = object()  # el paralelo lanzó al calcularlo: se repite por la vía general, donde lanzaba


def traslape_de(modo_ventanas: str) -> int:
    """Lo que suma un traslape en ``ventana_dia``: 7 en el modo antiguo, 0 en ``"v23"``."""
    return 0 if comprobar_modo(modo_ventanas) == VENTANAS_V23 else BLOQUES_POR_DIA


def dia_enteros(conteos: Sequence[Any], desde: int, traslape: int, modo_ventanas: str) -> Any:
    """``ventana_dia(conteos, desde, modo_ventanas=…)`` si el día son ``int``; si no, la general.

    En el original, ``k`` clases en un bloque suman primero el hueco con el bloque anterior
    (``b − previo − 1``, nunca negativo entre bloques distintos) y luego ``k − 1`` traslapes; un
    ``k`` negativo (verdadero en JS, sin vueltas) marca el bloque como primero o último y no suma.
    """
    if desde + BLOQUES_POR_DIA > len(conteos):
        return ventana_dia(conteos, desde, modo_ventanas=modo_ventanas)
    previo, total, primero, ultimo, n = -1, 0, -1, -1, 0
    for b in range(BLOQUES_POR_DIA):
        k = conteos[desde + b]
        if type(k) is not int:
            return ventana_dia(conteos, desde, modo_ventanas=modo_ventanas)
        if not k:
            continue
        if primero < 0:
            primero = b
        ultimo = b
        if k > 0:
            if previo >= 0:
                total += b - previo - 1
            total += (k - 1) * traslape
            previo = b
            n += k
    if n < 2:
        return 0
    if primero <= 3 and ultimo >= 4:
        total += 1
    return total


class VentanaRapida:
    """``ventana_de_conteos(conteos, ventana_ideal, modo_ventanas=…)`` con el umbral calculado una vez.

    El umbral (y la validación de ``"v23"``) se calcula en el primer uso, que es donde el original
    lo calcularía por primera vez: si lanza, lanza en el mismo punto.
    """

    __slots__ = ("ventana_ideal", "modo", "_umbral", "_traslape")

    def __init__(self, ventana_ideal: object, modo_ventanas: str) -> None:
        self.ventana_ideal = ventana_ideal
        self.modo = modo_ventanas
        self._umbral: Any = None
        self._traslape = 0

    def __call__(self, conteos: Sequence[Any]) -> Any:
        return self.penalizada(self.dias(conteos))

    def dias(self, conteos: Sequence[Any]) -> list[Any]:
        """La ventana cruda de cada día (calcula antes el umbral, como el original)."""
        if self._umbral is None:
            self._umbral = umbral_ventana(self.ventana_ideal, modo_ventanas=self.modo)
            self._traslape = traslape_de(self.modo)
        return [dia_enteros(conteos, d, self._traslape, self.modo) for d in _DIAS]

    def actualizar(self, dias: list[Any], conteos: Sequence[Any], casillas: Any) -> None:
        """Rehace en ``dias`` los días de ``casillas`` (todos, si es ``_GENERAL``)."""
        tocados = range(len(_DIAS)) if casillas is _GENERAL else {i // BLOQUES_POR_DIA for i in casillas}
        for d in tocados:
            dias[d] = dia_enteros(conteos, _DIAS[d], self._traslape, self.modo)

    def penalizada(self, dias: Sequence[Any]) -> Any:
        """``penalizar_ventana`` de la suma (con ``int`` el orden de la suma no cambia nada)."""
        total = 0
        for v in dias:
            total += v
        return penalizar_ventana(total, self._umbral)


# Memo de una fotografía (Sesión Rendimiento): lo que solo depende de ``bloques_por_paralelo``, que no
# cambia mientras se reparte, por clave del paralelo. Quien lo crea lo usa con un solo dict de bloques.
Memo = dict[str, dict[str, Any]]


def nuevo_memo() -> Memo:
    """Memo vacío para ``asignar_alumno(memo=…)``, válido para un solo ``bloques_por_paralelo``."""
    return {"ranuras": {}, "indices": {}}


def ranuras(bloques_por_paralelo: Mapping[str, Any], p: object, memo: Memo | None) -> list[int]:
    """Las ranuras de ``backtrack`` para ``p`` (de memoria si ya se calcularon)."""
    if memo is None:
        return [x for b in _bloques(bloques_por_paralelo, p) if (x := _ranura(b)) is not None]
    k = clave_js(p)
    r = memo["ranuras"].get(k)
    if r is None:
        r = memo["ranuras"][k] = [x for b in _bloques(bloques_por_paralelo, p) if (x := _ranura(b)) is not None]
    return r


def _indices(bloques_por_paralelo: Mapping[str, Any], p: object, memo: Memo | None) -> Any:
    """Las casillas que ``sumar_bloques`` toca (y ``_indice_conteo`` mira) para ``p``, o ``_GENERAL``."""
    k = clave_js(p)
    r = memo["indices"].get(k) if memo is not None else None
    if r is None:
        try:
            r = [i for b in _bloques(bloques_por_paralelo, p) if (i := _indice_conteo(b)) is not None]
        except Exception:  # noqa: BLE001 — la vía general lo lanzará en el mismo punto que el original
            r = _GENERAL
        if memo is not None:
            memo["indices"][k] = r
    return r


def sumar(conteos: MutableSequence[Any], bpp: Mapping[str, Any], p: object, signo: int, memo: Memo | None) -> Any:
    """``sumar_bloques(conteos, _bloques(bpp, p), signo)``; con conteos ``int``, por las casillas.
    Devuelve las casillas tocadas (o ``_GENERAL``)."""
    ind = _indices(bpp, p, memo)
    if ind is _GENERAL:
        sumar_bloques(conteos, _bloques(bpp, p), signo)
        return ind
    for i in ind:
        conteos[i] += signo
    return ind


def _libre(conteos: Sequence[Any], bpp: Mapping[str, Any], p: object, memo: Memo | None) -> bool:
    """Ninguna casilla de ``p`` está ocupada (lo que mira la mejora local antes de probarlo)."""
    ind = _indices(bpp, p, memo)
    if ind is _GENERAL:
        return not any((i := _indice_conteo(b)) is not None and conteos[i] > 0 for b in _bloques(bpp, p))
    for i in ind:
        if conteos[i] > 0:
            return False
    return True


def sumar_ocupacion_rapida(ocupacion: MutableMapping[str, Any], p: object, signo: int) -> None:
    """``sumar_ocupacion(ocupacion, p, signo)``: con ``p`` texto y su valor ``int``, en el sitio; si no, la general."""
    if type(p) is str and p != "__proto__":
        v = ocupacion.get(p)
        if type(v) is int:
            ocupacion[p] = v + signo
            return
    sumar_ocupacion(ocupacion, p, signo)


def clave_rapida(x: object) -> str:
    """``clave_js(x)``: un ``int`` de hasta 2⁵³ se escribe igual en JS y en Python (``str``)."""
    if type(x) is int and -9007199254740992 <= x <= 9007199254740992:
        return str(x)
    return clave_js(x)


def enteros(conteos: Sequence[Any]) -> bool:
    """Conteos de la vía rápida: 35 ``int`` (no ``bool``) en una lista."""
    return type(conteos) is list and len(conteos) == TOTAL_BLOQUES and all(type(x) is int for x in conteos)


def busqueda_enteros(orden: Sequence[object], asignacion: MutableMapping[str, Any], conteos: list[int],
                      ocupacion: MutableMapping[str, Any], curso_paralelos: Mapping[str, Any],
                      bpp: Mapping[str, Any], ventana: VentanaRapida, memo: Memo | None) -> None:
    """El bucle de ``busqueda_local``, paso por paso, con conteos ``int``.

    La ventana de cada día se guarda en ``dias`` y solo se rehacen los días que tocan las casillas
    sumadas o restadas: ``ventana.penalizada(dias)`` es siempre ``ventana_de_conteos(conteos)``.
    """
    dias: list[Any] | None = None
    mejora = True
    while mejora:
        mejora = False
        for curso in orden:
            k = clave_js(curso)
            id_actual = leer(asignacion, k)
            if not verdadero(id_actual):
                continue
            if dias is None:
                dias = ventana.dias(conteos)
            v_actual = ventana.penalizada(dias)
            ia = sumar(conteos, bpp, id_actual, -1, memo)
            ventana.actualizar(dias, conteos, ia)
            candidatos = curso_paralelos.get(k) if verdadero(curso_paralelos.get(k)) else []
            aceptado = False
            for id_nuevo in candidatos:
                if _identicos(id_nuevo, id_actual) or not _libre(conteos, bpp, id_nuevo, memo):
                    continue
                ib = sumar(conteos, bpp, id_nuevo, 1, memo)
                ventana.actualizar(dias, conteos, ib)
                if ventana.penalizada(dias) < v_actual:
                    asignacion[k] = id_nuevo
                    sumar_ocupacion_rapida(ocupacion, id_actual, -1)
                    sumar_ocupacion_rapida(ocupacion, id_nuevo, 1)
                    mejora = aceptado = True
                    break
                ventana.actualizar(dias, conteos, sumar(conteos, bpp, id_nuevo, -1, memo))
            if not aceptado:
                ventana.actualizar(dias, conteos, sumar(conteos, bpp, id_actual, 1, memo))


__all__ = ["Memo", "VentanaRapida", "busqueda_enteros", "clave_rapida", "dia_enteros", "enteros", "nuevo_memo",
           "ranuras", "sumar", "sumar_ocupacion_rapida", "traslape_de"]
