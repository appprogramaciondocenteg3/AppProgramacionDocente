"""Comparador diferencial propio de la revisión de la Sesión 10 (movimientos).

Genera grillas y predicciones al azar (datos inventados: siglas ``Q…``, profesores
ANA…FELI), arma cada escenario por separado en el motor y en PF_Todo.gs (Node,
``correr.js``) y compara las llamadas con orden de claves. NaN, -0, ±∞ y undefined van
marcados. Cada diferencia se vuelve a correr con ``ordenar_v8``/``ordenar_numeros``
cambiados por el algoritmo de V8 12.4 (Node 22): si así coincide, la diferencia es de la
versión de V8 (H8) y no real. También revisa que Python no modifique lo que recibe y el
invariante «incremental == recálculo» en cadenas de movimientos (en Python y en Node).

Uso (desde la raíz): backend/.venv/bin/python tools/paridad/diferencial-movimientos/comparar.py "$PWD" 30 1
(argumentos: raíz, escenarios, semilla). Imprime las llamadas por tipo, las diferencias
por clase y ejemplos; sale con código 1 si hay alguna REAL o el invariante falla.
"""

from __future__ import annotations

import copy
import json
import math
import random
import subprocess
import sys
from collections import Counter

RAIZ = sys.argv[1]
sys.path.insert(0, RAIZ + "/backend")

import motor.movimientos  # noqa: E402,F401

man = sys.modules["motor.movimientos.analisis"]
mes = sys.modules["motor.movimientos.estado"]
msu = sys.modules["motor.movimientos.sugerencias"]  # el atributo del paquete es la función
from motor.catalogo import construir_catalogo  # noqa: E402
from motor.config import config_por_defecto  # noqa: E402
from motor.constantes import BLOQUES_TEXTO, DIAS_TEXTO, TOTAL_BLOQUES  # noqa: E402
from motor.fotografia import construir_fotografia, cursos_por_alumno  # noqa: E402
from motor.metricas import estado_desde_fotografia  # noqa: E402
from motor.movimientos import (aplicar_movimiento, bloques_del_paralelo, cambios_desde_foto,  # noqa: E402
                               choques_del_paralelo, choques_por_bloque, conflictos_del_bloque,
                               conflictos_del_paralelo, contexto, mejor_destino, resumen_tras_movimiento,
                               sugerencias)
from motor.objeto_js import clave_js  # noqa: E402
from motor.recursos import construir_recursos  # noqa: E402

N = int(sys.argv[2])
rnd = random.Random(int(sys.argv[3]))
NAN = math.nan


# ---------- codificación ----------

def enc(x):
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return x
    if isinstance(x, (int, float)):
        x = float(x)
        if math.isnan(x):
            return {"$n": "NaN"}
        if math.isinf(x):
            return {"$n": "Infinity" if x > 0 else "-Infinity"}
        if x == 0 and math.copysign(1, x) < 0:
            return {"$n": "-0"}
        return {"$f": x}
    if isinstance(x, (list, tuple)):
        return [enc(v) for v in x]
    if isinstance(x, dict):
        return {"$o": [[clave_js(k), enc(v)] for k, v in x.items()]}
    raise TypeError(type(x))


def a_js(x):
    """Argumento para Node: NaN, ±∞ y -0 marcados; dicts como pares."""
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x) or (x == 0 and math.copysign(1, x) < 0)):
        return enc(x)
    if isinstance(x, (list, tuple)):
        return [a_js(v) for v in x]
    if isinstance(x, dict):
        return {"$o": [[clave_js(k), a_js(v)] for k, v in x.items()]}
    return x


def marcas(x, hallado):
    """Anota NaN, -0 e ±∞ que aparecen en una salida codificada."""
    if isinstance(x, dict):
        if "$n" in x:
            hallado[x["$n"]] += 1
        for v in x.values():
            marcas(v, hallado)
    elif isinstance(x, list):
        for v in x:
            marcas(v, hallado)


# ---------- ordenar como V8 12.4 (para separar H8) ----------

def _v8_12(valores, comparador, total=True):
    a = list(valores)
    n = len(a)
    if n >= 64:
        return _ORIG_V8(a, comparador, total=total)
    corrida = 1
    if n >= 2:
        corrida = 2
        desc = comparador(a[1], a[0]) < 0
        ant = a[1]
        for act in a[2:]:
            o = comparador(act, ant)
            if (not o < 0) if desc else (o < 0):
                break
            ant = act
            corrida += 1
        if desc:
            a[:corrida] = a[:corrida][::-1]
    for i in range(corrida, n):
        p = a[i]
        lo, hi = 0, i
        while lo < hi:
            mid = lo + ((hi - lo) >> 1)
            if comparador(p, a[mid]) < 0:
                hi = mid
            else:
                lo = mid + 1
        a[lo + 1:i + 1] = a[lo:i]
        a[lo] = p
    return a


_ORIG_V8 = msu.ordenar_v8
_ORIG_NUM = mes.ordenar_numeros


def con_v8_12(f):
    """Corre ``f`` con ordenar_v8/ordenar_numeros de V8 12.4 en todos los módulos del motor."""
    def num12(v):
        return _v8_12(v, lambda x, y: x - y)

    def g(*a):
        cambiados = []
        for nombre, mod in list(sys.modules.items()):
            if not nombre.startswith("motor") or nombre == "motor.objeto_js":
                continue
            for attr, nuevo in (("ordenar_v8", _v8_12), ("ordenar_numeros", num12)):
                if hasattr(mod, attr):
                    cambiados.append((mod, attr, getattr(mod, attr)))
                    setattr(mod, attr, nuevo)
        try:
            return f(*a)
        finally:
            for mod, attr, viejo in cambiados:
                setattr(mod, attr, viejo)
    return g


# ---------- generador de grillas (propio de esta revisión) ----------

PROFES = [("A", "ANA"), ("B", "BETO"), ("C", "CARLA"), ("D", "DANI"), ("E", "EVA")]
NOMBRES_PROF = ["ANA", "BETO", "CARLA", "DANI", "EVA", "FELI", "ANA, BETO", "", "CARLA, EVA", "BETO"]
ACTS = ["CATEDRA", "CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO", "SEMINARIO", "catedra", ""]


def etiqueta(b):
    return DIAS_TEXTO[b // 7] + " " + BLOQUES_TEXTO[b % 7]


def grilla():
    salas = rnd.randint(2, 5)
    fila0 = ["", "", ""]
    for s in range(salas):
        fila0 += [f"S{s + 1}", f"capac: {rnd.randint(10, 80)}", "", "", ""]
    fila0 += ["", "", "", "", ""]
    fila1 = ["", "", "Bloque"] + ["Curso", "Actividad", "Profesores", "Sala", "Est"] * salas
    fila1 += ["Disponibilidad", "Disponibilidad Agregados", "", "sigla", "profesor"]
    filas = [fila0, fila1]
    for b in range(TOTAL_BLOQUES):
        f = [etiqueta(b), "", BLOQUES_TEXTO[b % 7]] + [""] * (5 * salas)
        disp = [s for s, _ in PROFES if rnd.random() < 0.7]
        agreg = [s for s, _ in PROFES if s not in disp and rnd.random() < 0.15]
        f += [", ".join(disp), ", ".join(agreg), ""]
        f += list(PROFES[b]) if b < len(PROFES) else ["", ""]
        filas.append(f)
    # Con un grupo pequeño de bloques, muchos paralelos chocan (choques triples).
    pool = rnd.sample(range(TOTAL_BLOQUES), rnd.randint(4, 9)) if rnd.random() < 0.5 else list(range(TOTAL_BLOQUES))
    libres = [(b, s) for b in pool for s in range(salas)]
    rnd.shuffle(libres)

    def poner(hoja, act, prof, b, s):
        c = 3 + 5 * s
        filas[2 + b][c:c + 5] = [hoja, act, prof, f"S{s + 1}", rnd.randint(0, 40)]

    asig = [f"Q{chr(65 + rnd.randrange(26))}{chr(65 + rnd.randrange(26))}{100 + i}" for i in range(rnd.randint(3, 9))]
    for a in asig:
        for j in range(rnd.randint(1, 4)):
            for _ in range(rnd.randint(1, 3)):
                if not libres:
                    break
                b, s = libres.pop()
                prof = rnd.choice(NOMBRES_PROF)
                poner(f"{a}-{j + 1}", rnd.choice(ACTS), prof, b, s)
                if rnd.random() < 0.15:  # el mismo bloque en otra sala (actividad quizá distinta)
                    otra = [x for x in libres if x[0] == b]
                    if otra:
                        libres.remove(otra[0])
                        poner(f"{a}-{j + 1}", rnd.choice(ACTS), prof, b, otra[0][1])
    if rnd.random() < 0.7:
        for _ in range(rnd.randint(1, 2)):
            if libres:
                b, s = libres.pop()
                poner("QXT900-XX", "CATEDRA", "ANA", b, s)
        asig.append("QXT900")
    sin_alumnos = asig[0] if rnd.random() < 0.4 else None
    pred = [["alumno", "asignaturas"]]
    elegibles = [a for a in asig if a != sin_alumnos]
    for i in range(rnd.randint(15, 110)):
        lista = [rnd.choice(elegibles) for _ in range(rnd.randint(1, 6))]
        if rnd.random() < 0.05:
            lista.append("QNO000")
        pred.append([i + 1, ", ".join(lista)])
    return filas, pred


def extra():
    protegidos = rnd.choice([["Ju 7 - 8"], [], None, "rand", "rand", ["lu 1-2", "Ma 3 - 4", "Vi 13-14"]])
    if protegidos == "rand":
        protegidos = [etiqueta(b) for b in rnd.sample(range(TOTAL_BLOQUES), rnd.randint(1, 6))]
    return {"semilla": rnd.choice([12345, 7, rnd.randrange(2**32), -5]), "ventanaIdeal": rnd.choice([2, 3, 4, 5, 6]),
            "usarBusquedaLocal": rnd.random() < 0.7, "bloquesProtegidos": protegidos}


# ---------- escenario y llamadas en Python ----------

def escenario(h, p, ex):
    cfg = config_por_defecto()
    cfg.update(ex)
    cat = construir_catalogo(h, cfg)
    foto = construir_fotografia(cursos_por_alumno(p, cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    rec = construir_recursos(h, cat)
    return {"cfg": cfg, "cat": cat, "foto": foto, "est": est, "rec": rec, "ctx": contexto(cat, foto, cfg, rec)}


def cadena(s, pasos):
    cat, foto, est = s["cat"], s["foto"], s["est"]
    salida = []
    for p, desde, hasta, reubicar in pasos:
        ctx = contexto(cat, foto, s["cfg"], s["rec"])
        r = aplicar_movimiento(est, ctx, p, desde, hasta, {"reubicar": reubicar})
        foto = list(foto)
        for x in r["reubicaciones"]:
            foto[x["alumno"]] = x["paralelos"]
        cat = dict(cat, bloquesPorParalelo=r["bloquesPorParalelo"])
        est = r["estado"]
        recalculo = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], s["cfg"]["ventanaIdeal"])
        salida.append({"resumen": r["resumen"], "estado": est, "recalculo": recalculo})
    return salida


def llamar(s, a):
    fn = a[0]
    ctx, est = s["ctx"], s["est"]
    if fn == "sug":
        return sugerencias(est, ctx, a[1], a[2], a[3], a[4])
    if fn == "mejor":
        return mejor_destino(est, ctx, a[1], a[2])
    if fn == "aplicar":
        return aplicar_movimiento(est, ctx, a[1], a[2], a[3], a[4])
    if fn == "choques":
        return choques_del_paralelo(ctx, a[1])
    if fn == "confPar":
        return conflictos_del_paralelo(ctx, a[1], a[2])
    if fn == "porBloque":
        return choques_por_bloque(ctx, a[1])
    if fn == "confBloque":
        return conflictos_del_bloque(ctx, a[1], a[2], a[3])
    if fn == "bloquesDel":
        return bloques_del_paralelo(ctx, a[1], a[2], choques_por_bloque(ctx, a[1]) if a[3] else a[4])
    if fn == "cambios":
        mov = aplicar_movimiento(est, ctx, a[1], a[2], a[3])
        foto = {} if a[4] == "vacio" else None if a[4] == "nulo" else s["cat"]["bloquesPorParalelo"]
        return cambios_desde_foto(foto, mov["bloquesPorParalelo"])
    if fn == "resumenTras":
        c2 = dict(ctx, estado=est, replicas=a[5], busquedaLocal=a[6])
        return resumen_tras_movimiento(c2, a[1], a[2], a[3], a[4])
    if fn == "cadena":
        return cadena(s, a[1])
    raise ValueError(fn)


LIMITES = [35, 10, None, 0, -3, NAN, 50, 1, 5, 2.7]
OPCIONES = [None, {"reubicar": False}, {"reubicar": True}, {"reubicar": True, "profesorSupuesto": "ANA"},
            {"profesorSupuesto": "BETO, CARLA"}, {"reubicar": 1}]
RAROS = [-1, 35, 40, NAN, math.inf, -0.0, 2**31, 34, 0]


def llamadas(s):
    bpp = s["cat"]["bloquesPorParalelo"]
    pars = list(bpp)
    sin_alumnos = [p for p in pars if p not in s["ctx"]["indice"]]
    extras = ["QZZ999-01"] + sin_alumnos[:1]
    out = []
    for p in pars:
        for b in bpp[p]:
            out.append(["sug", p, b, 35, {"reubicar": False}])
            out.append(["sug", p, b, 35, {"reubicar": True}])
            out.append(["sug", p, b, rnd.choice(LIMITES), rnd.choice(OPCIONES)])
        ajeno = rnd.choice([b for b in range(TOTAL_BLOQUES) if b not in bpp[p]] or [0])
        out.append(["sug", p, ajeno, 35, rnd.choice(OPCIONES)])
        out.append(["sug", p, rnd.choice([-1, 35, NAN]), rnd.choice(LIMITES), rnd.choice(OPCIONES)])
        out.append(["mejor", p, rnd.choice(OPCIONES)])
        o = bpp[p][0]
        for d in RAROS:
            out.append(["aplicar", p, o, d, {"reubicar": rnd.random() < 0.5}])
        out.append(["aplicar", p, ajeno, rnd.randrange(TOTAL_BLOQUES), {"reubicar": True}])
        out.append(["aplicar", p, o, o, {"reubicar": True}])
    for p in pars + extras:
        bl = bpp.get(p) or []
        out.append(["choques", p])
        out.append(["confPar", p, rnd.choice([8, None, 0, -1, 2, 100000])])
        out.append(["porBloque", p])
        for b in bl + [rnd.randrange(TOTAL_BLOQUES)]:
            out.append(["confBloque", p, b, rnd.choice([8, None, 1, -2])])
        out.append(["bloquesDel", p, bl[0] if bl else None, rnd.random() < 0.7, None])
    for p in extras:
        out.append(["mejor", p, None])
        out.append(["sug", p, 3, 35, {"reubicar": True}])
    for _ in range(3):
        p = rnd.choice(pars)
        out.append(["cambios", p, bpp[p][0], rnd.randrange(TOTAL_BLOQUES), rnd.choice(["foto", "vacio", "nulo"])])
        out.append(["resumenTras", p, bpp[p][0], rnd.randrange(TOTAL_BLOQUES), rnd.random() < 0.6,
                    rnd.choice([1, 3, None, 0]), rnd.random() < 0.5])
    for _ in range(2):
        pasos, bloques = [], {q: list(v) for q, v in bpp.items()}
        for _ in range(rnd.randint(5, 15)):
            q = rnd.choice(pars)
            if not bloques[q]:
                continue
            desde = rnd.choice(bloques[q])
            hasta = rnd.randrange(TOTAL_BLOQUES)
            pasos.append([q, desde, hasta, rnd.random() < 0.6])
            nuevos = [b for b in bloques[q] if b != desde]
            if hasta not in nuevos:
                nuevos.append(hasta)
            bloques[q] = sorted(nuevos)
        out.append(["cadena", pasos])
    return out


def nombre_error(e):
    return type(e).__name__ + ": " + str(e)


def main():
    escenarios, py = [], []
    for _ in range(N):
        h, p = grilla()
        ex = extra()
        s = escenario(h, p, ex)
        ll = llamadas(s)
        escenarios.append({"H": h, "P": p, "extra": a_js(ex), "llamadas": [a_js(c) for c in ll]})
        py.append((s, ll))
    proc = subprocess.run(["node", RAIZ + "/tools/paridad/diferencial-movimientos/correr.js", RAIZ],
                          input=json.dumps(escenarios), capture_output=True, text=True, check=True)
    js = json.loads(proc.stdout)
    por_tipo, clases, hallado, ejemplos = Counter(), Counter(), Counter(), []
    stats = Counter()
    invariante_ok = True
    for (s, ll), j in zip(py, js, strict=True):
        base = {"bpp": enc(s["cat"]["bloquesPorParalelo"]), "foto": enc(s["foto"]), "est": enc(s["est"]),
                "indice": enc(s["ctx"]["indice"]), "ocupacion": enc(s["ctx"]["ocupacion"])}
        if base != j["base"]:
            clases["BASE"] += 1
            ejemplos.append(("BASE", [k for k in base if base[k] != j["base"][k]]))
            continue
        if j["mut"]:
            clases["MUT_JS"] += 1
        for c, rj in zip(ll, j["res"], strict=True):
            por_tipo[c[0]] += 1
            antes = enc([s["est"], s["ctx"]["ocupacion"], s["cat"]["bloquesPorParalelo"], s["ctx"]["indice"],
                         s["foto"]])
            try:
                rp = {"ok": enc(llamar(s, copy.deepcopy(c)))}
            except Exception as e:  # noqa: BLE001
                rp = {"err": nombre_error(e)}
            if enc([s["est"], s["ctx"]["ocupacion"], s["cat"]["bloquesPorParalelo"], s["ctx"]["indice"],
                    s["foto"]]) != antes:
                clases["MUT_PY"] += 1
                ejemplos.append(("MUT_PY", c[:3]))
            marcas(rj, hallado)
            if c[0] == "sug" and "ok" in rj:
                for sg in rj["ok"]:
                    d = dict(sg["$o"])
                    stats["sugerencias"] += 1
                    stats["con reubicados"] += d["reubicados"]["$f"] > 0
                    stats["con conflictos"] += len(d["conflictos"]) > 0
                    stats["con clave protegida"] += any("clave protegida" in t for t in d["conflictos"])
            if c[0] == "cadena" and "ok" in rp:
                for paso_py, paso_js in zip(rp["ok"], rj.get("ok", []), strict=False):
                    dp, dj = dict(paso_py["$o"]), dict(paso_js["$o"])
                    stats["pasos de cadena"] += 1
                    if dp["estado"] != dp["recalculo"] or dj["estado"] != dj["recalculo"]:
                        invariante_ok = False
                        ejemplos.append(("INVARIANTE", c[1][:3]))
            if rp == rj:
                clases["IGUAL"] += 1
                continue
            if "err" in rp and rp["err"].startswith("NotImplementedError"):
                clases["NotImplementedError"] += 1
                continue
            try:
                r12 = {"ok": enc(con_v8_12(llamar)(s, copy.deepcopy(c)))}
            except Exception as e:  # noqa: BLE001
                r12 = {"err": nombre_error(e)}
            if r12 == rj:
                clases["H8"] += 1
                continue
            clases["REAL"] += 1
            if len(ejemplos) < 30:
                ejemplos.append(("REAL", c, str(rp)[:600], str(rj)[:600]))
    print("llamadas por tipo:", dict(por_tipo))
    print("clases:", dict(clases))
    print("valores especiales en las salidas de Node:", dict(hallado))
    print("estadísticas:", dict(stats))
    print("invariante incremental == recálculo:", "se cumple" if invariante_ok else "FALLA")
    for e in ejemplos[:30]:
        print(*e, sep="\n  ")
    sys.exit(1 if clases["REAL"] or clases["BASE"] or clases["MUT_PY"] or not invariante_ok else 0)


if __name__ == "__main__":
    main()
