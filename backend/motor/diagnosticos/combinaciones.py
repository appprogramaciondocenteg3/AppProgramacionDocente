"""¿Se pueden tomar juntas estas asignaturas? (R-DIA-01).

HANDOFF §4.9; specs/diagnosticos-exportar/SPEC.md. Reproduce el original tal cual:
orden de las asignaturas, poda, límite de nodos, las mejores con el ``sort`` estable de
V8 y la búsqueda del mínimo de choques subiendo el tope de 1 a 20.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping, Sequence
from typing import Any

from motor.constantes import TOTAL_BLOQUES
from motor.formato import numero_js, orden_utf16_js
from motor.metricas import VENTANAS_ANTIGUO, ventana_cruda
from motor.metricas.modo import comprobar_modo
from motor.movimientos.estado import bloques_de, sin_prototipo
from motor.objeto_js import clave_js, igual_estricto, ordenar_v8, verdadero

_MEJORES = 5
_LIMITE_NODOS = 2000000
_TOPE_MAXIMO = 20


def _paralelos_de(curso_paralelos: Mapping[str, Any], a: object) -> list[Any]:
    """``catalogo.cursoParalelos[a] || []``."""
    k = clave_js(a)
    sin_prototipo(curso_paralelos, k, "asignatura")
    v = curso_paralelos.get(k)
    return v if verdadero(v) else []


def _celda(b: object) -> int | None:
    """La posición de ``conteo[b]`` que JS lee, o ``None`` si cae fuera de 0…34.

    Fuera del arreglo (``NaN``, negativo, ≥ 35) ``conteo[b]`` es ``undefined``:
    ``undefined > 0`` es falso y ``undefined++`` da ``NaN``, que tampoco es > 0, así que
    esos bloques nunca suman choques ni entran en las ventanas. Un id de texto lanza
    ``TypeError`` (el catálogo nunca los da; decisión de la Sesión 10).
    """
    if isinstance(b, bool) or not isinstance(b, numbers.Real):
        raise TypeError(f"bloque {b!r}: los ids de bloque son números")
    x = float(b)
    if math.isnan(x) or x != math.floor(x) or not 0 <= x < TOTAL_BLOQUES:
        return None
    return int(x)


def _orden_mejores(x: Mapping[str, Any], y: Mapping[str, Any]) -> float:
    return (x["choques"] - y["choques"]) or (x["ventanas"] - y["ventanas"])


def _buscar(items: Sequence[Mapping[str, Any]], bpp: Mapping[str, Any], tope: int, contar_hasta: int,
            k_mejores: Any, limite: Any, modo_ventanas: str) -> dict[str, Any]:
    """``buscar`` interno de pfCombinaciones_: cuántas hojas cumplen el tope y las mejores."""
    conteo = [0] * TOTAL_BLOQUES
    elegidos: list[Any] = []
    mejores: list[dict[str, Any]] = []
    estado = {"n": 0, "nodos": 0, "cortado": False, "minimo": math.inf}
    celdas = [[[_celda(b) for b in bloques_de(bpp, p)] for p in it["ps"]] for it in items]

    def agregar_mejor(choques: int) -> None:
        bloques = [b for b in range(TOTAL_BLOQUES) for _ in range(conteo[b])]
        mejores.append({"paralelos": list(elegidos), "choques": choques, "ventanas": ventana_cruda(bloques, modo_ventanas=modo_ventanas)})
        mejores[:] = ordenar_v8(mejores, _orden_mejores, total=True)
        if len(mejores) > k_mejores:
            mejores.pop()

    def rec(i: int, choques: int) -> None:
        if estado["cortado"]:
            return
        estado["nodos"] += 1
        if estado["nodos"] > limite:
            estado["cortado"] = True
            return
        if i == len(items):
            if choques < estado["minimo"]:
                estado["minimo"] = choques
            if choques <= tope:
                estado["n"] += 1
                agregar_mejor(choques)
            return
        ps = items[i]["ps"]
        for j, p in enumerate(ps):
            nuevos = 0
            for c in celdas[i][j]:
                if c is None:
                    continue
                if conteo[c] > 0:
                    nuevos += 1
                conteo[c] += 1
            if choques + nuevos <= tope:
                elegidos.append(p)
                rec(i + 1, choques + nuevos)
                elegidos.pop()
            for c in celdas[i][j]:
                if c is not None:
                    conteo[c] -= 1
            if contar_hasta and estado["n"] >= contar_hasta:
                return

    rec(0, 0)
    return {"cuantas": estado["n"], "mejores": mejores, "cortado": estado["cortado"], "minimo": estado["minimo"]}


def _chocan(ba: Sequence[Any], bb: Sequence[Any]) -> bool:
    return any(any(igual_estricto(x, y) for y in bb) for x in ba)


def combinaciones(catalogo: Mapping[str, Any], asignaturas: Sequence[Any],
                  opciones: Mapping[str, Any] | None = None, *,
                  modo_ventanas: str = VENTANAS_ANTIGUO) -> dict[str, Any]:
    """Combinaciones de un paralelo por asignatura, con poda (R-DIA-01).

    Devuelve las claves en el orden de JS: ``asignaturas`` (las que tienen paralelos, por
    número de paralelos y luego clave), ``sinParalelos``, ``total`` (producto del número
    de paralelos), ``sinChoque``, ``cortado``, ``minChoques`` y ``mejores`` (hasta
    ``opciones["mejores"] || 5``: menos choques y luego menos ventanas crudas). Sin ninguna
    combinación libre, además ``conMinimo``, ``siempreChocan`` y ``sinEstaSePuede``. Con
    menos de 2 asignaturas con paralelos: ``sinChoque = total``, ``mejores = []`` y
    ``minChoques = 0``. Una asignatura repetida cuenta dos veces.

    ``modo_ventanas``: cómo se cuentan las ventanas de ``mejores`` (RC3, ``motor.metricas.modo``);
    quien tiene la configuración lo lee con ``modo_ventanas_de_config``.

    Origen: PF_Todo.gs › pfCombinaciones_
    """
    comprobar_modo(modo_ventanas)
    opciones = opciones or {}
    k_mejores = opciones.get("mejores") if verdadero(opciones.get("mejores")) else _MEJORES
    limite = opciones.get("limiteNodos") if verdadero(opciones.get("limiteNodos")) else _LIMITE_NODOS
    k_mejores, limite = numero_js(k_mejores), numero_js(limite)
    cp = catalogo["cursoParalelos"]
    bpp = catalogo["bloquesPorParalelo"]
    con = [a for a in asignaturas if _paralelos_de(cp, a)]
    lista = [{"a": a, "ps": sorted(_paralelos_de(cp, a), key=orden_utf16_js)} for a in con]
    distintas = len({orden_utf16_js(x["a"]) for x in lista}) == len(lista)
    lista = ordenar_v8(lista, lambda x, y: (len(x["ps"]) - len(y["ps"]))
                       or (-1 if orden_utf16_js(x["a"]) < orden_utf16_js(y["a"]) else 1), total=distintas)
    sin_paralelos = [a for a in asignaturas if not _paralelos_de(cp, a)]
    total: int | float = 1
    for x in lista:
        # JS redondea en cada producto: pasado 2^53 se sigue en flotante (revisión de la
        # Sesión 12, H2; antes se redondeaba una sola vez al final y podía diferir).
        total *= len(x["ps"])
        if total > 2**53:
            total = float(total)

    r: dict[str, Any] = {"asignaturas": [x["a"] for x in lista], "sinParalelos": sin_paralelos, "total": total}
    if len(lista) < 2:
        r["sinChoque"] = total
        r["mejores"] = []
        r["minChoques"] = 0
        return r

    libre = _buscar(lista, bpp, 0, 0, k_mejores, limite, modo_ventanas)
    r["sinChoque"] = libre["cuantas"]
    r["cortado"] = libre["cortado"]
    if libre["cuantas"] > 0:
        r["minChoques"] = 0
        r["mejores"] = libre["mejores"]
        return r

    tope = 1
    otra: dict[str, Any] | None = None
    while tope <= _TOPE_MAXIMO:
        otra = _buscar(lista, bpp, tope, 0, k_mejores, limite, modo_ventanas)
        if otra["cuantas"] > 0 or otra["cortado"]:
            break
        tope += 1
    assert otra is not None  # el ciclo corre al menos una vez
    r["minChoques"] = tope if otra["cuantas"] else None
    r["conMinimo"] = otra["cuantas"]
    r["mejores"] = otra["mejores"]
    r["cortado"] = r["cortado"] or otra["cortado"]

    siempre_chocan = []
    for i in range(len(lista)):
        for j in range(i + 1, len(lista)):
            siempre = all(_chocan(bloques_de(bpp, pa), bloques_de(bpp, pb))
                          for pa in lista[i]["ps"] for pb in lista[j]["ps"])
            if siempre:
                siempre_chocan.append({"a": lista[i]["a"], "b": lista[j]["a"]})
    r["siempreChocan"] = siempre_chocan
    r["sinEstaSePuede"] = [lista[q]["a"] for q in range(len(lista))
                           if _buscar([x for k, x in enumerate(lista) if k != q], bpp, 0, 1,
                                      k_mejores, limite, modo_ventanas)["cuantas"] > 0]
    return r


__all__ = ["combinaciones"]
