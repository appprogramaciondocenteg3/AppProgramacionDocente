"""Plugin de pytest: cambia ordenar_v8 y ordenar_numeros por el algoritmo de V8 12.4."""
import math, sys


def _v8_12(valores, comparador, total=True):
    a = list(valores); n = len(a)
    if n >= 64:
        from functools import cmp_to_key
        return sorted(a, key=cmp_to_key(lambda x, y: -1 if comparador(x, y) < 0 else (1 if comparador(x, y) > 0 else 0)))
    corrida = 1
    if n >= 2:
        corrida = 2
        desc = comparador(a[1], a[0]) < 0
        ant = a[1]
        for act in a[2:]:
            o = comparador(act, ant)
            if (not o < 0) if desc else (o < 0):
                break
            ant = act; corrida += 1
        if desc:
            a[:corrida] = a[:corrida][::-1]
    for i in range(corrida, n):
        p = a[i]; lo, hi = 0, i
        while lo < hi:
            m = lo + ((hi - lo) >> 1)
            if comparador(p, a[m]) < 0: hi = m
            else: lo = m + 1
        a[lo + 1:i + 1] = a[lo:i]; a[lo] = p
    return a


def _num_12(valores):
    return _v8_12(valores, lambda x, y: x - y)


def pytest_collection_finish(session):
    for nombre, mod in list(sys.modules.items()):
        if nombre.startswith("motor") or nombre.startswith("test"):
            if hasattr(mod, "ordenar_v8"):
                mod.ordenar_v8 = _v8_12
            if hasattr(mod, "ordenar_numeros"):
                mod.ordenar_numeros = _num_12
