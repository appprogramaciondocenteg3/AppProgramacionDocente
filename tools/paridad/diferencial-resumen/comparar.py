"""Comparador diferencial propio de la segunda revisión (Sesión 8).

Genera casos al azar (datos inventados), los corre en PF_Todo.gs (Node, correr.js) y en
el motor, y compara con orden de claves. NaN, -0, ±∞, undefined y los int de más de
2**53 van marcados. Cada diferencia se vuelve a correr con ``ordenar_v8`` cambiado por
el algoritmo de V8 12.4 (Node 22: corrida inicial también con menos de 8): si así
coincide, la diferencia es de la versión de V8 (H8) y no real.

Uso (desde la raíz): backend/.venv/bin/python tools/paridad/diferencial-resumen/comparar.py "$PWD" 3000 11
Imprime los casos por función, las diferencias por clase (REAL, H8, NotImplementedError)
y su motivo; deja ejemplos en difs-SEMILLA.txt junto al script (no se sube).
"""

from __future__ import annotations

import copy
import json
import math
import random
import subprocess
import sys
from collections import Counter, defaultdict

RAIZ = sys.argv[1]
sys.path.insert(0, RAIZ + "/backend")

import motor.objeto_js as oj  # noqa: E402
import motor.resumen.choques as rch  # noqa: E402
import motor.resumen.cifras as rci  # noqa: E402
from motor.constantes import etiqueta_bloque  # noqa: E402
from motor.resumen import (armar_resumen, bloques_texto, choques_principales,  # noqa: E402
                           distribucion_texto, filas_resumen, texto_modo, texto_resumen)

N = int(sys.argv[2])
rnd = random.Random(int(sys.argv[3]))


# ---------- codificación ----------

def enc(x):
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return x
    if isinstance(x, int):
        if abs(x) > 2**53 and int(float(x)) != x:
            return {"$big": str(x)}
        return {"$f": float(x)}
    if isinstance(x, float):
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
        return {"$o": [[k if isinstance(k, str) else _clave(k), enc(v)] for k, v in x.items()]}
    raise TypeError(type(x))


def _clave(k):
    from motor.objeto_js import clave_js
    return clave_js(k)


def a_js(x):
    """Entrada para Node: números como JSON (un int grande va exacto y JS lo redondea)."""
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return x
    if isinstance(x, int):
        return x
    if isinstance(x, float):
        if math.isnan(x):
            return {"$n": "NaN"}
        if math.isinf(x):
            return {"$n": "Infinity" if x > 0 else "-Infinity"}
        if x == 0 and math.copysign(1, x) < 0:
            return {"$n": "-0"}
        return x
    if isinstance(x, (list, tuple)):
        return [a_js(v) for v in x]
    if isinstance(x, dict):
        return {"$o": [[_clave(k), a_js(v)] for k, v in x.items()]}
    raise TypeError(type(x))


# ---------- ordenar_v8 como V8 12.4 (para separar H8) ----------

_ORIG = oj.ordenar_v8


def ordenar_v8_12(valores, comparador, total=True):
    a = list(valores)
    n = len(a)
    if n >= 64:
        return _ORIG(a, comparador, total=total)
    corrida = 1
    if n >= 2:
        corrida = 2
        descendente = comparador(a[1], a[0]) < 0
        anterior = a[1]
        for actual in a[2:]:
            order = comparador(actual, anterior)
            if (not order < 0) if descendente else (order < 0):
                break
            anterior = actual
            corrida += 1
        if descendente:
            a[:corrida] = a[:corrida][::-1]
    for inicio in range(corrida, n):
        pivote = a[inicio]
        izq, der = 0, inicio
        while izq < der:
            medio = izq + ((der - izq) >> 1)
            if comparador(pivote, a[medio]) < 0:
                der = medio
            else:
                izq = medio + 1
        a[izq + 1: inicio + 1] = a[izq:inicio]
        a[izq] = pivote
    return a


def con_v8_12(f):
    def g(*a):
        rci.ordenar_v8 = rch.ordenar_v8 = ordenar_v8_12
        try:
            return f(*a)
        finally:
            rci.ordenar_v8 = rch.ordenar_v8 = _ORIG
    return g


# ---------- generadores ----------

RAROS = [math.nan, math.inf, -math.inf, -0.0, None, True, False, "", "0", "x", "2", 1.5, -1, 0, 1e308]
NOMBRES = ["AAA1001", "BBB2002", "CCC3003", "MAT1000", "😀X", "ＡB", "A", "Q|1", "ZZ9", "ab", "Ab",
           "FIN100-14", "IER010"]


def paralelo():
    base = rnd.choice(NOMBRES)
    suf = rnd.choice(["-01", "-02", "-03", "-XX", "-xx", "-06", "-100", "", "-😀", "-1"])
    return base + suf


def bloque():
    r = rnd.random()
    if r < 0.8:
        return rnd.randrange(35)
    return rnd.choice([math.nan, 35, -1, 1.5, "03", "a", "NaN", "Infinity", -0.0, 2**32 - 1, None, True, "7"])


def catalogo(n_asig=None):
    n = rnd.randrange(0, 12) if n_asig is None else n_asig
    asign, cp, bp = [], {}, {}
    for _ in range(n):
        a = rnd.choice(NOMBRES) if rnd.random() < 0.7 else f"S{rnd.randrange(10**6)}"
        if rnd.random() < 0.03:
            a = rnd.choice([1, 2.5, None])
        asign.append(a)
        k = _clave(a)
        r = rnd.random()
        if r < 0.05:
            continue
        ps = sorted({paralelo() if rnd.random() < 0.5 else f"{k}-{i:02d}" for i in range(rnd.randrange(0, 6))})
        rnd.shuffle(ps)
        cp[k] = ps
        for p in ps:
            if rnd.random() < 0.9:
                bp[p] = [bloque() for _ in range(rnd.randrange(0, 5))]
                if rnd.random() < 0.05:
                    bs = bp[p]
                    bp[p] = {str(i): b for i, b in enumerate(bs)}
                    bp[p]["length"] = rnd.choice([len(bs), str(len(bs)), len(bs) - 0.5])
    return {"asignaturas": asign, "cursoParalelos": cp, "bloquesPorParalelo": bp}


def valor_ocup():
    r = rnd.random()
    if r < 0.7:
        return rnd.randrange(0, 60)
    if r < 0.8:
        return rnd.choice([2**53, 2**53 + 1, 2**53 - 1, 2**60 + 3, 10**17 + 1])
    return rnd.choice([math.nan, math.inf, None, True, False, -0.0, 2.5, -3, 1e308])


def ocupacion(cat):
    oc = {}
    for ps in cat["cursoParalelos"].values():
        for p in ps:
            if rnd.random() < 0.85:
                oc[p] = valor_ocup()
    if rnd.random() < 0.2:
        oc[5] = 3  # clave int
    return oc


def numero_estado():
    r = rnd.random()
    if r < 0.7:
        return rnd.randrange(0, 50)
    if r < 0.85:
        return rnd.choice([2**53, 2**53 + 1, 2**53 + 7, 2**60 + 1, 10**16 + 1, -(2**53) - 1])
    return rnd.choice(RAROS)


def histograma():
    r = rnd.random()
    if r < 0.6:
        return {"0": numero_estado(), "1": rnd.randrange(5)}
    if r < 0.7:
        return {0: numero_estado(), 2: 1}
    if r < 0.8:
        return {"1": 2}
    if r < 0.9:
        return [numero_estado(), 1]
    return rnd.choice(["80", "", "😀", [], {}])


def fotografia(cat):
    r = rnd.random()
    if r < 0.08:
        return None
    if r < 0.12:
        return []
    if r < 0.16:
        return rnd.choice(["😀ab", "AB", "😀"])
    ps = [p for v in cat["cursoParalelos"].values() for p in v] or ["A-01", "B-01"]
    filas = []
    for _ in range(rnd.randrange(0, 12)):
        q = rnd.random()
        fila = [rnd.choice(ps) for _ in range(rnd.randrange(0, 5))]
        if rnd.random() < 0.03:
            fila.append(rnd.choice([None, 5, True]))
        if q < 0.05:
            fila = None
        elif q < 0.1:
            fila = "".join(rnd.choice(["😀", "A", "B"]) for _ in range(rnd.randrange(1, 4)))
        elif q < 0.15:
            d = {str(i): v for i, v in enumerate(fila)}
            d["length"] = rnd.choice([len(fila), str(len(fila)), len(fila) + 1])
            fila = d
        filas.append(fila)
    return filas


def caso_resumen():
    cat = catalogo()
    if rnd.random() < 0.1:
        # Pares surrogados escritos como dos sustitutos sueltos o como un carácter.
        for p in list(cat["bloquesPorParalelo"])[:1]:
            cat["bloquesPorParalelo"]["\ud83d"] = [1]
            cat["bloquesPorParalelo"]["\ude00"] = [1]
    est = {"conCarga": numero_estado(), "histChoques": histograma(), "totChoques": numero_estado(),
           "totVentanaCruda": numero_estado()}
    r = rnd.choice([1, 1, 3, 20, 0, None, "", "2", "x", -1, 2.5, -0.0, True, math.inf, 2**53 + 1])
    lim = rnd.choice([8, 8, None, 0, 2, -2, "3", 1.5, math.inf, 2**53 + 1, 2**64])
    return [cat, ocupacion(cat), est, r, rnd.choice([True, False, 0, 1, "", "x", None]), lim, fotografia(cat)]


def caso_choques():
    cat = catalogo(rnd.randrange(1, 14))
    foto = fotografia(cat)
    if foto is None:
        foto = []
    return [foto, cat["bloquesPorParalelo"], rnd.choice([10, None, 0, 3, -1, "2", 2**53 + 1, math.inf])]


def numero_txt():
    return rnd.choice([0.05, 0.049999, -0.05, 999.95, 1e21, 5e-324, 2**53, 2**53 + 1, 1.25, 3, math.nan,
                       math.inf, -0.0, None, "1,5", "2", True, 12345.678, -2.35])


def resumen_a_mano():
    res = {}
    for k in ["busquedaLocal", "alumnos", "alumnosConChoque", "porcentajeConChoque", "choques",
              "ventanasPorAlumno", "desbalance", "asignaturasConVarios"]:
        if rnd.random() < 0.9:
            res[k] = numero_txt() if k != "busquedaLocal" else rnd.choice([True, False, "", 0, None])
    res["peores"] = []
    for _ in range(rnd.randrange(0, 4)):
        p = {"paralelos": [{"alumnos": numero_txt()} if rnd.random() < 0.9 else {} for _ in range(rnd.randrange(0, 4))]}
        if rnd.random() < 0.9:
            p["curso"] = rnd.choice(NOMBRES + [None, 5])
        if rnd.random() < 0.9:
            p["desviacion"] = numero_txt()
        res["peores"].append(p)
    if rnd.random() < 0.9:
        ct = []
        for _ in range(rnd.randrange(0, 4)):
            p = {"bloques": [{"bloque": rnd.choice(["Lu 1 - 2", None, 5])} if rnd.random() < 0.9 else {}
                             for _ in range(rnd.randrange(0, 3))]}
            for k in ("a", "b"):
                if rnd.random() < 0.9:
                    p[k] = rnd.choice(NOMBRES + [None, 7])
            if rnd.random() < 0.9:
                p["alumnos"] = numero_txt()
            if rnd.random() < 0.9:
                p["servicio"] = rnd.choice([True, False, 0, "x", None])
            ct.append(p)
        res["choquesTop"] = ct if rnd.random() < 0.9 else rnd.choice([None, 0, ""])
    return res


def caso_ordenar():
    n = rnd.choice([rnd.randrange(0, 8), rnd.randrange(8, 64), rnd.randrange(64, 200)])
    tipo = rnd.choice(["resta", "peores", "bloques"])
    if tipo == "resta":
        vals = [rnd.choice([rnd.randrange(10), rnd.random(), math.inf, -math.inf, -0.0]) for _ in range(n)]
    elif tipo == "peores":
        nombres = rnd.sample(range(10**6), n)
        vals = [{"desviacion": rnd.choice([rnd.randrange(4), math.inf, -math.inf, -0.0, -1.5]),
                 "curso": f"S{i}"} for i in nombres]
        if rnd.random() < 0.3:
            for v in vals:
                v["desviacion"] = math.nan
    else:
        vals = [{"idBloque": rnd.choice([rnd.randrange(35), math.inf, -math.inf, -0.0, 1.5])} for _ in range(n)]
    return [vals, tipo]


CMP = {
    "resta": lambda x, y: x - y,
    "peores": rci._comparar_peores,
    "bloques": lambda x, y: x["idBloque"] - y["idBloque"],
}

FUN = {
    "armar_resumen": (caso_resumen, lambda a: armar_resumen(*a)),
    "choques_principales": (caso_choques, lambda a: choques_principales(*a)),
    "filas_resumen": (lambda: [resumen_a_mano()], lambda a: filas_resumen(*a)),
    "texto_resumen": (lambda: [resumen_a_mano()], lambda a: texto_resumen(*a)),
    "texto_modo": (lambda: [{k: numero_txt() for k in ("busquedaLocal", "ventanasPorAlumno", "desbalance", "replicas")
                             if rnd.random() < 0.85}], lambda a: texto_modo(*a)),
    "etiqueta_bloque": (lambda: [rnd.choice([rnd.randrange(-40, 80), bloque(), numero_txt(), 2**53 + 1, -(2**53) - 3])],
                        lambda a: etiqueta_bloque(*a)),
    "ordenar_v8": (caso_ordenar, lambda a: oj.ordenar_v8(a[0], CMP[a[1]], total=True)),
    "cortar_lista_js": (lambda: [list(range(rnd.randrange(0, 15))), rnd.choice(
        [3, -2, 1.5, "2", " 4 ", "0x3", math.nan, math.inf, -math.inf, 2**53 + 1, -(2**64), None, True, "", "1e1", -0.0])],
                        lambda a: oj.cortar_lista_js(*a)),
}


def _peor():
    return {"paralelos": [{"alumnos": numero_txt()} for _ in range(rnd.randrange(0, 4))]}


def _par():
    return {"bloques": [{"bloque": rnd.choice(["Lu 1 - 2", None, 5, "Ma 3 - 4"])} if rnd.random() < 0.85 else {}
                        for _ in range(rnd.randrange(0, 4))]}


FUN["distribucion_texto"] = (lambda: [_peor()], lambda a: distribucion_texto(*a))
FUN["bloques_texto"] = (lambda: [_par()], lambda a: bloques_texto(*a))


NIE = Counter()


def correr_py(f, args):
    antes = json.dumps(enc(args), sort_keys=False)
    try:
        r = {"ok": enc(f(args))}
    except NotImplementedError as e:
        r = {"err": "NotImplementedError"}
        NIE[str(e)[:45]] += 1
    except Exception as e:  # noqa: BLE001
        r = {"err": type(e).__name__}
    try:
        r["mut"] = json.dumps(enc(args)) != antes
    except Exception:  # noqa: BLE001
        r["mut"] = True
    return r


def igual(py, js):
    if "err" in py or "err" in js:
        if "err" in py and "err" in js:
            return "ambos lanzan" if py["err"] == js["err"] else "ambos lanzan (otro tipo)"
        return False
    return "igual" if json.dumps(py["ok"]) == json.dumps(_js_a_enc(js["ok"])) else False


def _js_a_enc(x):
    """Los $f de Node pasan a float (3 y 3.0 son el mismo double)."""
    if isinstance(x, list):
        return [_js_a_enc(v) for v in x]
    if isinstance(x, dict):
        if "$f" in x:
            return {"$f": float(x["$f"])}
        if "$o" in x:
            return {"$o": [[k, _js_a_enc(v)] for k, v in x["$o"]]}
    return x


def motivo(py, js):
    if "err" in py or "err" in js:
        return f"py {py.get('err', 'ok')} / js {js.get('err', 'ok')}"
    return primera(py["ok"], _js_a_enc(js["ok"]), "")


def primera(a, b, ruta):
    if isinstance(a, dict) and "$o" in a and isinstance(b, dict) and "$o" in b:
        ka, kb = [k for k, _ in a["$o"]], [k for k, _ in b["$o"]]
        if ka != kb:
            return ruta + " claves"
        for (k, va), (_, vb) in zip(a["$o"], b["$o"]):
            if json.dumps(va) != json.dumps(vb):
                return primera(va, vb, ruta + "." + k)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return ruta + " largo"
        for i, (va, vb) in enumerate(zip(a, b)):
            if json.dumps(va) != json.dumps(vb):
                return primera(va, vb, ruta + "[]")
    return ruta + f" {json.dumps(a)[:40]} vs {json.dumps(b)[:40]}"


def main():
    totales = Counter()
    diferencias = defaultdict(list)
    motivos = Counter()
    for nombre, (gen, f) in FUN.items():
        casos = [gen() for _ in range(N)]
        entrada = json.dumps([{"fn": nombre, "args": a_js(a)} for a in casos])
        out = subprocess.run(["node", __import__("os").path.dirname(__import__("os").path.abspath(sys.argv[0])) + "/correr.js", RAIZ], input=entrada,
                             capture_output=True, text=True, check=True)
        res_js = json.loads(out.stdout)
        for args, js in zip(casos, res_js):
            if js["mut"]:
                totales[(nombre, "JS modifica la entrada")] += 1
            a = copy.deepcopy(args)
            py = correr_py(f, a)
            if py["mut"]:
                diferencias[(nombre, "Python modifica la entrada")].append(args)
            v = igual(py, js)
            totales[(nombre, "casos")] += 1
            if v:
                totales[(nombre, v)] += 1
                continue
            if py.get("err") == "NotImplementedError":
                clase = "NotImplementedError (documentado)"
            else:
                py12 = correr_py(con_v8_12(f), copy.deepcopy(args))
                clase = "H8 (versión de V8)" if igual(py12, js) else "REAL"
            diferencias[(nombre, clase)].append((args, py, js))
            motivos[(nombre, clase, motivo(py, js))] += 1
    for k in sorted(totales):
        print("total", k, totales[k])
    for k in sorted(diferencias):
        print("dif", k, len(diferencias[k]))
    print("NIE", dict(NIE))
    for k in sorted(motivos, key=str):
        print("motivo", k, motivos[k])
    with open(__import__("os").path.dirname(__import__("os").path.abspath(sys.argv[0])) + f"/difs-{sys.argv[3]}.txt", "w") as fh:
        for k, lst in diferencias.items():
            for item in lst[:15]:
                fh.write(f"{k}\n{item!r}\n\n")


main()
