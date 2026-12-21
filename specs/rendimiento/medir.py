"""Medición de la Sesión Rendimiento (specs/rendimiento/SPEC.md). Solo datos inventados.

Desde backend/, con el entorno:  .venv/bin/python ../specs/rendimiento/medir.py [--perfil] [--modo antiguo|corregido]

Arma ``grilla_inventada(1, salas=8, asignaturas=30, alumnos=2600)`` con cada alumno repetido
10 veces (26 000 alumnos simulados, R = 10) y mide, sobre el paralelo con más inscritos:

- ``fotografia``: un reparto completo (``construir_fotografia``), lo que cuesta el resto;
- ``mover``: ``cambios.mover_clase(modo="v07")`` a la primera sala libre de un destino;
- ``verificar``: ``cambios.verificar_destino`` a ese destino («repartir de nuevo a todos»);
- ``sugerencias``: ``sugerencias_detalladas`` reubicando, todos los destinos, modo ``"v07"``;
- ``sug_antiguo``: lo mismo en el modo ``"antiguo"`` de V-07, sin reubicar y reubicando;
- ``afectados``: ``resumen_tras_movimiento`` reubicando (``/simular`` con «afectados»);
- ``verif_antes``: ``verificar``, con el ``antes`` ya calculado (``antes=``; no existía antes de la sesión).

Imprime los tiempos y una huella (sha256) de los resultados: antes y después de optimizar
tiene que ser la misma, en cada modo.
"""

from __future__ import annotations

import argparse
import cProfile
import hashlib
import json
import platform
import pstats
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "backend"), str(RAIZ / "backend" / "tests")]

from apoyo_movimientos import grilla_inventada  # noqa: E402

from motor.cambios import mover_clase, validar_simulacion  # noqa: E402
from motor.cambios.grilla import fila_de_bloque, salas_libres  # noqa: E402
from motor.cambios.pendientes import contexto_de_trabajo, trabajo_inicial  # noqa: E402
from motor.cambios.simulacion import simulacion_completa  # noqa: E402
from motor.cambios.verificacion import verificar_destino  # noqa: E402
from motor.config import config_por_defecto  # noqa: E402
from motor.fotografia import construir_fotografia, cursos_por_alumno  # noqa: E402
from motor.movimientos import resumen_tras_movimiento  # noqa: E402
from motor.movimientos.detalle import sugerencias_detalladas  # noqa: E402

REPLICAS = 10
MODOS = {
    "antiguo": {},
    "corregido": {"modoNormalizacion": "v09", "modoVentanas": "v23"},
}


def escenario(modo: str):
    grilla, pred = grilla_inventada(1, salas=8, asignaturas=30, alumnos=2600)
    filas = [pred[0]] + [f for f in pred[1:] for _ in range(REPLICAS)]
    cfg = config_por_defecto()
    cfg.update(MODOS[modo])
    t = trabajo_inicial(grilla, filas, cfg, REPLICAS, True)
    ctx = contexto_de_trabajo(t, cfg)
    paralelo = max(ctx["indice"], key=lambda p: len(ctx["indice"][p]))
    desde = ctx["bloquesPorParalelo"][paralelo][0]
    entrada = next(x for x in ctx["catalogo"]["entradas"] if x["paralelo"] == paralelo and x["bloque"] == desde
                   and not x["replica"])
    destino, sala = None, None
    for b in range(35):
        if b in ctx["bloquesPorParalelo"][paralelo]:
            continue
        libres = salas_libres(t["grilla"], fila_de_bloque(t["grilla"], b), -1, None, cfg)
        if not libres:
            continue
        v = validar_simulacion(t["grilla"], cfg, ctx["recursos"],
                               {"paralelo": paralelo, "fila": entrada["fila"] + 1, "columna": entrada["columna"] + 1,
                                "destino": b, "columnaDestino": libres[0]["columna"]})
        if "error" not in v and not v["bloqueado"]:  # mover_clase(modo="v07") lo aceptará
            destino, sala = b, libres[0]["columna"]
            break
    return {"cfg": cfg, "pred": filas, "t": t, "ctx": ctx, "paralelo": paralelo, "desde": desde,
            "entrada": entrada, "destino": destino, "sala": sala}


def casos(e):
    cfg, t, ctx = e["cfg"], e["t"], e["ctx"]

    def fotografia():
        cat = ctx["catalogo"]
        return construir_fotografia(cursos_por_alumno(e["pred"], cat, cfg), cat, cfg)["fotografia"]

    def mover():
        n = mover_clase(t, cfg, e["pred"], e["entrada"], e["paralelo"], e["desde"], e["destino"], e["sala"],
                        modo="v07")
        return {"fotografia": n["fotografia"], "estado": n["estado"], "pendientes": n["pendientes"]}

    def verificar():
        v = validar_simulacion(t["grilla"], cfg, ctx["recursos"],
                               {"paralelo": e["paralelo"], "fila": e["entrada"]["fila"] + 1,
                                "columna": e["entrada"]["columna"] + 1, "destino": e["destino"],
                                "columnaDestino": e["sala"]})
        return verificar_destino(t["grilla"], v["clases"], e["paralelo"], e["destino"], e["pred"], cfg, True,
                                 REPLICAS, t["fotografia"])

    def verificar_antes():  # con antes= (Sesión Rendimiento): lo que tardaría si la API guarda el «antes»
        if "antes" not in e:
            e["antes"] = simulacion_completa(t["grilla"], e["pred"], cfg, True, REPLICAS)["resumen"]
        v = validar_simulacion(t["grilla"], cfg, ctx["recursos"],
                               {"paralelo": e["paralelo"], "fila": e["entrada"]["fila"] + 1,
                                "columna": e["entrada"]["columna"] + 1, "destino": e["destino"],
                                "columnaDestino": e["sala"]})
        return verificar_destino(t["grilla"], v["clases"], e["paralelo"], e["destino"], e["pred"], cfg, True,
                                 REPLICAS, t["fotografia"], antes=e["antes"])

    def sugerencias():
        return sugerencias_detalladas(ctx["estado"], ctx, e["paralelo"], e["desde"], 35,
                                      {"reubicar": True}, modo="v07")

    def sugerencias_antiguo():  # el orden del modo antiguo de V-07, sin reubicar y reubicando
        return [sugerencias_detalladas(ctx["estado"], ctx, e["paralelo"], e["desde"], 35, {"reubicar": r})
                for r in (False, True)]

    def afectados():  # /simular con «afectados», reubicando
        return resumen_tras_movimiento(ctx, e["paralelo"], e["desde"], e["destino"], True)

    return {"fotografia": fotografia, "mover": mover, "verificar": verificar, "sugerencias": sugerencias,
            "sug_antiguo": sugerencias_antiguo, "afectados": afectados,
            "verif_antes": verificar_antes}


def huella(x) -> str:
    return hashlib.sha256(json.dumps(x, sort_keys=False, default=str).encode()).hexdigest()[:16]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=list(MODOS), action="append")
    ap.add_argument("--perfil", action="store_true", help="cProfile de cada caso (los 15 primeros por tiempo propio)")
    ap.add_argument("--veces", type=int, default=1, help="repeticiones; se informa la mejor")
    ap.add_argument("--solo", action="append")
    a = ap.parse_args()
    print(f"# {platform.processor() or platform.machine()} · Python {platform.python_version()} · {platform.system()}")
    for modo in a.modo or list(MODOS):
        e = escenario(modo)
        print(f"## modo {modo}: {len(e['pred']) - 1} alumnos simulados, {e['paralelo']} "
              f"({len(e['ctx']['indice'][e['paralelo']])} inscritos) de {e['desde']} a {e['destino']} sala {e['sala']}")
        for nombre, f in casos(e).items():
            if a.solo and nombre not in a.solo:
                continue
            mejor, r = float("inf"), None
            for _ in range(a.veces):
                t0 = time.perf_counter()
                r = f()
                mejor = min(mejor, time.perf_counter() - t0)
            print(f"{nombre:12s} {mejor:7.2f} s  huella {huella(r)}")
            if a.perfil:
                p = cProfile.Profile()
                p.runcall(f)
                pstats.Stats(p).sort_stats("tottime").print_stats(15)


if __name__ == "__main__":
    main()
