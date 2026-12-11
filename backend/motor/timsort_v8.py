"""``Array.prototype.sort(comparador)`` de V8 completo, también con 64 o más elementos.

``objeto_js.ordenar_v8`` reproduce V8 hasta 63 elementos y con más usa ``sorted``, que solo
coincide si el comparador es un orden (si no, lanza ``NotImplementedError``). En los choques
de malla un semestre que no es número («Electivo») rompe el orden y es alcanzable (revisión
de la Sesión 12, H1). Aquí, el TimSort de V8 (``third_party/v8/builtins/array-sort.tq``):
corridas, inserción binaria, ``MergeCollapse``, galope con ``minGallop`` y ``MergeLow`` /
``MergeHigh``. Comprobado contra Node 26 (V8 14.6) con comparadores no consistentes de 64 a
3000 elementos. Sin un orden el estándar no fija el resultado: otra versión de V8 puede dar
otro (H8 de catalogo-grilla). Con un orden da lo mismo que ``sorted``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from motor.objeto_js import ordenar_v8

_MIN_GALOPE = 7  # kMinGallopWins


def _min_corrida(n: int) -> int:
    """``ComputeMinRunLength``."""
    r = 0
    while n >= 64:
        r |= n & 1
        n >>= 1
    return n + r


class _Orden:
    """El estado de ``ArrayTimSort`` sobre la lista ``a``."""

    def __init__(self, a: list[Any], comparar: Callable[[Any, Any], float]) -> None:
        self.a = a
        self.cmp = comparar
        self.min_galope = _MIN_GALOPE
        self.corridas: list[list[int]] = []  # [base, largo]

    def menor(self, x: Any, y: Any) -> bool:
        """``Compare(x, y) < 0`` (un ``NaN`` no es menor)."""
        return self.cmp(x, y) < 0

    def corrida(self, bajo: int, alto: int) -> int:
        """``CountAndMakeRun``: largo de la corrida desde ``bajo``; una que baja se invierte."""
        siguiente = bajo + 1
        if siguiente == alto:
            return 1
        a = self.a
        largo = 2
        baja = self.menor(a[siguiente], a[bajo])
        anterior = a[siguiente]
        for i in range(siguiente + 1, alto):
            actual = a[i]
            es_menor = self.menor(actual, anterior)
            if (not es_menor) if baja else es_menor:
                break
            anterior = actual
            largo += 1
        if baja:
            a[bajo:bajo + largo] = a[bajo:bajo + largo][::-1]
        return largo

    def insercion(self, bajo: int, inicio: int, alto: int) -> None:
        """``BinaryInsertionSort``."""
        a = self.a
        if bajo == inicio:
            inicio += 1
        for i in range(inicio, alto):
            pivote = a[i]
            izq, der = bajo, i
            while izq < der:
                medio = izq + ((der - izq) >> 1)
                if self.menor(pivote, a[medio]):
                    der = medio
                else:
                    izq = medio + 1
            a[izq + 1:i + 1] = a[izq:i]
            a[izq] = pivote

    def galope_izq(self, arr: list[Any], clave: Any, base: int, largo: int, pista: int) -> int:
        """``GallopLeft``."""
        ultimo, desp = 0, 1
        if self.menor(arr[base + pista], clave):
            maximo = largo - pista
            while desp < maximo:
                if not self.menor(arr[base + pista + desp], clave):
                    break
                ultimo = desp
                desp = (desp << 1) + 1
            desp = min(desp, maximo)
            ultimo += pista
            desp += pista
        else:
            maximo = pista + 1
            while desp < maximo:
                if self.menor(arr[base + pista - desp], clave):
                    break
                ultimo = desp
                desp = (desp << 1) + 1
            desp = min(desp, maximo)
            ultimo, desp = pista - desp, pista - ultimo
        ultimo += 1
        while ultimo < desp:
            m = ultimo + ((desp - ultimo) >> 1)
            if self.menor(arr[base + m], clave):
                ultimo = m + 1
            else:
                desp = m
        return desp

    def galope_der(self, arr: list[Any], clave: Any, base: int, largo: int, pista: int) -> int:
        """``GallopRight``."""
        ultimo, desp = 0, 1
        if self.menor(clave, arr[base + pista]):
            maximo = pista + 1
            while desp < maximo:
                if not self.menor(clave, arr[base + pista - desp]):
                    break
                ultimo = desp
                desp = (desp << 1) + 1
            desp = min(desp, maximo)
            ultimo, desp = pista - desp, pista - ultimo
        else:
            maximo = largo - pista
            while desp < maximo:
                if self.menor(clave, arr[base + pista + desp]):
                    break
                ultimo = desp
                desp = (desp << 1) + 1
            desp = min(desp, maximo)
            ultimo += pista
            desp += pista
        ultimo += 1
        while ultimo < desp:
            m = ultimo + ((desp - ultimo) >> 1)
            if self.menor(clave, arr[base + m]):
                desp = m
            else:
                ultimo = m + 1
        return desp

    def mezclar_bajo(self, base_a: int, largo_a: int, base_b: int, largo_b: int) -> None:
        """``MergeLow`` (la corrida A, la más corta, va a un arreglo temporal)."""
        a = self.a
        tmp = a[base_a:base_a + largo_a]
        dest, ct, cb = base_a, 0, base_b
        a[dest], dest, cb = a[cb], dest + 1, cb + 1
        largo_b -= 1
        copiar_b = False
        if largo_b == 0:
            pass
        elif largo_a == 1:
            copiar_b = True
        else:
            min_galope = self.min_galope
            listo = False
            while not listo:
                gana_a = gana_b = 0
                while True:
                    if self.menor(a[cb], tmp[ct]):
                        a[dest], dest, cb = a[cb], dest + 1, cb + 1
                        gana_b, largo_b, gana_a = gana_b + 1, largo_b - 1, 0
                        if largo_b == 0:
                            listo = True
                            break
                        if gana_b >= min_galope:
                            break
                    else:
                        a[dest], dest, ct = tmp[ct], dest + 1, ct + 1
                        gana_a, largo_a, gana_b = gana_a + 1, largo_a - 1, 0
                        if largo_a == 1:
                            listo = copiar_b = True
                            break
                        if gana_a >= min_galope:
                            break
                if listo:
                    break
                min_galope += 1
                primera = True
                while gana_a >= _MIN_GALOPE or gana_b >= _MIN_GALOPE or primera:
                    primera = False
                    min_galope = max(1, min_galope - 1)
                    self.min_galope = min_galope
                    gana_a = self.galope_der(tmp, a[cb], ct, largo_a, 0)
                    if gana_a > 0:
                        a[dest:dest + gana_a] = tmp[ct:ct + gana_a]
                        dest += gana_a
                        ct += gana_a
                        largo_a -= gana_a
                        if largo_a == 1:
                            listo = copiar_b = True
                            break
                        if largo_a == 0:
                            listo = True
                            break
                    a[dest], dest, cb = a[cb], dest + 1, cb + 1
                    largo_b -= 1
                    if largo_b == 0:
                        listo = True
                        break
                    gana_b = self.galope_izq(a, tmp[ct], cb, largo_b, 0)
                    if gana_b > 0:
                        a[dest:dest + gana_b] = a[cb:cb + gana_b]
                        dest += gana_b
                        cb += gana_b
                        largo_b -= gana_b
                        if largo_b == 0:
                            listo = True
                            break
                    a[dest], dest, ct = tmp[ct], dest + 1, ct + 1
                    largo_a -= 1
                    if largo_a == 1:
                        listo = copiar_b = True
                        break
                if listo:
                    break
                min_galope += 1
                self.min_galope = min_galope
        if copiar_b:
            a[dest:dest + largo_b] = a[cb:cb + largo_b]
            a[dest + largo_b] = tmp[ct]
        elif largo_a > 0:
            a[dest:dest + largo_a] = tmp[ct:ct + largo_a]

    def mezclar_alto(self, base_a: int, largo_a: int, base_b: int, largo_b: int) -> None:
        """``MergeHigh`` (la corrida B, la más corta, va a un arreglo temporal)."""
        a = self.a
        tmp = a[base_b:base_b + largo_b]
        dest, ct, ca = base_b + largo_b - 1, largo_b - 1, base_a + largo_a - 1
        a[dest], dest, ca = a[ca], dest - 1, ca - 1
        largo_a -= 1
        copiar_a = False
        if largo_a == 0:
            pass
        elif largo_b == 1:
            copiar_a = True
        else:
            min_galope = self.min_galope
            listo = False
            while not listo:
                gana_a = gana_b = 0
                while True:
                    if self.menor(tmp[ct], a[ca]):
                        a[dest], dest, ca = a[ca], dest - 1, ca - 1
                        gana_a, largo_a, gana_b = gana_a + 1, largo_a - 1, 0
                        if largo_a == 0:
                            listo = True
                            break
                        if gana_a >= min_galope:
                            break
                    else:
                        a[dest], dest, ct = tmp[ct], dest - 1, ct - 1
                        gana_b, largo_b, gana_a = gana_b + 1, largo_b - 1, 0
                        if largo_b == 1:
                            listo = copiar_a = True
                            break
                        if gana_b >= min_galope:
                            break
                if listo:
                    break
                min_galope += 1
                primera = True
                while gana_a >= _MIN_GALOPE or gana_b >= _MIN_GALOPE or primera:
                    primera = False
                    min_galope = max(1, min_galope - 1)
                    self.min_galope = min_galope
                    k = self.galope_der(a, tmp[ct], base_a, largo_a, largo_a - 1)
                    gana_a = largo_a - k
                    if gana_a > 0:
                        dest -= gana_a
                        ca -= gana_a
                        a[dest + 1:dest + 1 + gana_a] = a[ca + 1:ca + 1 + gana_a]
                        largo_a -= gana_a
                        if largo_a == 0:
                            listo = True
                            break
                    a[dest], dest, ct = tmp[ct], dest - 1, ct - 1
                    largo_b -= 1
                    if largo_b == 1:
                        listo = copiar_a = True
                        break
                    k = self.galope_izq(tmp, a[ca], 0, largo_b, largo_b - 1)
                    gana_b = largo_b - k
                    if gana_b > 0:
                        dest -= gana_b
                        ct -= gana_b
                        a[dest + 1:dest + 1 + gana_b] = tmp[ct + 1:ct + 1 + gana_b]
                        largo_b -= gana_b
                        if largo_b == 1:
                            listo = copiar_a = True
                            break
                        if largo_b == 0:
                            listo = True
                            break
                    a[dest], dest, ca = a[ca], dest - 1, ca - 1
                    largo_a -= 1
                    if largo_a == 0:
                        listo = True
                        break
                if listo:
                    break
                min_galope += 1
                self.min_galope = min_galope
        if copiar_a:
            dest -= largo_a
            ca -= largo_a
            a[dest + 1:dest + 1 + largo_a] = a[ca + 1:ca + 1 + largo_a]
            a[dest] = tmp[ct]
        elif largo_b > 0:
            a[dest - (largo_b - 1):dest + 1] = tmp[0:largo_b]

    def mezclar_en(self, i: int) -> None:
        """``MergeAt``: mezcla las corridas ``i`` e ``i + 1``."""
        base_a, largo_a = self.corridas[i]
        base_b, largo_b = self.corridas[i + 1]
        self.corridas[i] = [base_a, largo_a + largo_b]
        del self.corridas[i + 1]
        k = self.galope_der(self.a, self.a[base_b], base_a, largo_a, 0)
        base_a += k
        largo_a -= k
        if largo_a == 0:
            return
        largo_b = self.galope_izq(self.a, self.a[base_a + largo_a - 1], base_b, largo_b, largo_b - 1)
        if largo_b == 0:
            return
        if largo_a <= largo_b:
            self.mezclar_bajo(base_a, largo_a, base_b, largo_b)
        else:
            self.mezclar_alto(base_a, largo_a, base_b, largo_b)

    def _invariante(self, n: int) -> bool:
        """``RunInvariantEstablished``."""
        if n < 2:
            return True
        c = self.corridas
        return c[n - 2][1] > c[n - 1][1] + c[n][1]

    def colapsar(self) -> None:
        """``MergeCollapse``."""
        c = self.corridas
        while len(c) > 1:
            n = len(c) - 2
            if not self._invariante(n + 1) or not self._invariante(n):
                if c[n - 1][1] < c[n + 1][1]:
                    n -= 1
                self.mezclar_en(n)
            elif c[n][1] <= c[n + 1][1]:
                self.mezclar_en(n)
            else:
                break

    def colapsar_todo(self) -> None:
        """``MergeForceCollapse``."""
        c = self.corridas
        while len(c) > 1:
            n = len(c) - 2
            if n > 0 and c[n - 1][1] < c[n + 1][1]:
                n -= 1
            self.mezclar_en(n)

    def ordenar(self) -> None:
        """``ArrayTimSortImpl``."""
        restante = len(self.a)
        bajo = 0
        min_corrida = _min_corrida(restante)
        while restante:
            largo = self.corrida(bajo, bajo + restante)
            if largo < min_corrida:
                forzado = min(min_corrida, restante)
                self.insercion(bajo, bajo + largo, bajo + forzado)
                largo = forzado
            self.corridas.append([bajo, largo])
            self.colapsar()
            bajo += largo
            restante -= largo
        self.colapsar_todo()


def ordenar_v8_completo(valores: Iterable[Any], comparador: Callable[[Any, Any], float]) -> list[Any]:
    """``lista.sort(comparador)`` de V8 14.6 con cualquier comparador y cualquier largo.

    Hasta 63 elementos es ``objeto_js.ordenar_v8``; con 64 o más, el TimSort de V8.
    """
    a = list(valores)
    if len(a) < 64:
        return ordenar_v8(a, comparador, total=False)
    _Orden(a, comparador).ordenar()
    return a


__all__ = ["ordenar_v8_completo"]
