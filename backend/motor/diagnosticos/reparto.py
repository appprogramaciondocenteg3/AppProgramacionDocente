"""Por qué los alumnos de una asignatura se reparten como se reparten (R-DIA-08).

HANDOFF §4.9; specs/diagnosticos-exportar/SPEC.md. Las cifras de ``por_que_reparto``
están en alumnos simulados; ``diagnostico_reparto`` divide por ``R`` para la frase.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from motor.catalogo import normalizacion_de
from motor.constantes import etiqueta_bloque
from motor.formato import cortar_js, fmt, numero_js, orden_utf16_js, redondear_js, texto_js
from motor.metricas import modo_ventanas_de_config, ventana_cruda
from motor.movimientos import cambios_desde_foto
from motor.movimientos.estado import bloques_de, sin_prototipo
from motor.objeto_js import clave_js, ordenar_claves, ordenar_numeros, ordenar_v8, verdadero


def _lista(d: Mapping[str, Any], k: object, que: str) -> list[Any]:
    """``d[k] || []`` con una clave de texto (una clave del prototipo no se reproduce)."""
    k = clave_js(k)
    sin_prototipo(d, k, que)
    v = d.get(k)
    return v if verdadero(v) else []


def _numero(paralelo: str) -> str:
    """``q.slice(-2).replace(/^0/, "")``."""
    n = cortar_js(paralelo, -2)
    return n[1:] if n.startswith("0") else n


def por_que_reparto(contexto: Mapping[str, Any], curso: str) -> dict[str, Any] | None:
    """Para cada paralelo de la asignatura: asignados, a cuántos de **todos** sus alumnos
    les chocaría (con sus otros ramos como están), a cuántos les conviene (los empates se
    reparten en fracciones), las 3 causas principales y las ventanas medias; además los
    paralelos relacionados que cambiaron de bloque desde la fotografía y si los choques
    explican el reparto (diferencia de % ≥ 5). ``None`` con menos de 2 paralelos.

    ``contexto``: el de ``movimientos.contexto`` (``catalogo``, ``fotografia``, ``indice``,
    ``bloquesPorParalelo``) y, si la app la tiene, ``bloquesFoto``.

    Origen: PF_Todo.gs › pfPorQueReparto_
    """
    norm = normalizacion_de(contexto["catalogo"])  # el modo del catálogo (Sesión RC1b)
    modo_ventanas = modo_ventanas_de_config(contexto.get("config"))  # RC3
    cp = contexto["catalogo"].get("cursoParalelos")
    paralelos = sorted(_lista(cp if verdadero(cp) else {}, curso, "asignatura"), key=orden_utf16_js)
    if len(paralelos) < 2:
        return None
    bpp = contexto["bloquesPorParalelo"]
    indice = contexto["indice"]
    fotografia = contexto["fotografia"]
    vistos: set[Any] = set()
    alumnos: list[Any] = []
    for q in paralelos:
        for a in _lista(indice, q, "paralelo"):
            if a not in vistos:
                vistos.add(a)
                alumnos.append(a)
    filas = [{"paralelo": q, "numero": _numero(q), "alumnos": len(_lista(indice, q, "paralelo")),
              "chocarian": 0, "leConviene": 0, "sumaVentanas": 0, "causas": {}} for q in paralelos]
    relacionados = {q: True for q in paralelos}
    for a in alumnos:
        otros: dict[str, list[Any]] = {}
        bloques_otros: list[Any] = []
        suyos = fotografia[a] if 0 <= a < len(fotografia) and verdadero(fotografia[a]) else []
        for p in suyos:
            if norm.curso(p) == curso:
                continue
            relacionados[clave_js(p)] = True
            for b in bloques_de(bpp, p):
                otros.setdefault(texto_js(b), []).append(p)
                bloques_otros.append(b)
        choques: list[int] = []
        ventanas: list[float] = []
        for fila in filas:
            bq = bloques_de(bpp, fila["paralelo"])
            n_choques = 0
            con_quien: dict[str, dict[str, Any]] = {}
            for b in bq:
                ahi = otros.get(texto_js(b))
                if not ahi:
                    continue
                n_choques += len(ahi)
                for o in ahi:
                    con_quien.setdefault(clave_js(o), {})[texto_js(b)] = b
            if n_choques:
                fila["chocarian"] += 1
            for otro, bloques in ordenar_claves(con_quien).items():
                c = fila["causas"].setdefault(otro, {"alumnos": 0, "bloques": {}})
                c["alumnos"] += 1
                c["bloques"].update(bloques)
            v = ventana_cruda(bloques_otros + list(bq), modo_ventanas=modo_ventanas)
            choques.append(n_choques)
            ventanas.append(v)
            fila["sumaVentanas"] += v
        min_c = min(choques)
        min_v = math.inf
        for g in range(len(filas)):
            if choques[g] == min_c and ventanas[g] < min_v:
                min_v = ventanas[g]
        empatados = [h for h in range(len(filas)) if choques[h] == min_c and ventanas[h] == min_v]
        for e in empatados:
            filas[e]["leConviene"] += 1 / len(empatados)
    for fila in filas:
        lista = []
        for otro, c in ordenar_claves(fila["causas"]).items():
            bs = ordenar_numeros([numero_js(k) for k in ordenar_claves(c["bloques"])])
            lista.append({"con": otro, "alumnos": c["alumnos"], "bloques": [etiqueta_bloque(_entero(b)) for b in bs]})
        lista = ordenar_v8(lista, lambda x, y: (y["alumnos"] - x["alumnos"])
                           or (-1 if orden_utf16_js(x["con"]) < orden_utf16_js(y["con"]) else 1), total=True)
        fila["causas"] = lista[:3]
        fila["ventanas"] = fila["sumaVentanas"] / len(alumnos) if alumnos else 0
        del fila["sumaVentanas"]
    porc = [100 * f["chocarian"] / len(alumnos) if alumnos else 0 for f in filas]
    todos = cambios_desde_foto(contexto.get("bloquesFoto"), bpp)
    cambios = None if todos is None else [c for c in todos if relacionados.get(c["paralelo"])]
    return {"curso": curso, "total": len(alumnos), "filas": filas, "cambiosDesdeFoto": cambios,
            "explicaChoques": max(porc) - min(porc) >= 5}


def _entero(b: float) -> int | float:
    """``Number("7")`` es 7: la etiqueta se pide con el entero (como el id del catálogo)."""
    return int(b) if math.isfinite(b) and b == int(b) else b


def _t(x: object) -> str:
    return texto_js(x)


def diagnostico_reparto(rep: Mapping[str, Any] | None, paralelo: str, replicas: object = None,
                        busqueda_local: object = False) -> str:
    """Una frase que explica el reparto de un paralelo dentro de su asignatura: si tiene
    pocos alumnos (< 0,8 × el promedio) o más (> 1,2 ×) y por qué (choques si la
    diferencia es ≥ 5 puntos, ventanas con la mejora local, o un horario que cambió desde
    la fotografía). Las cifras de alumnos se dividen por ``replicas`` (``R || 1``).

    Origen: PF_Todo.gs › pfDiagnosticoReparto_
    """
    if not rep or not rep["filas"]:
        return ""
    r = replicas if verdadero(replicas) else 1
    candidatas = [x for x in rep["filas"] if x["paralelo"] == paralelo]
    if not candidatas:
        return ""
    f = candidatas[0]
    total = rep["total"] if verdadero(rep["total"]) else 1
    promedio = total / len(rep["filas"])

    def pct(x: Mapping[str, Any]) -> float:
        return redondear_js(100 * x["chocarian"] / total)

    lleno = ordenar_v8(rep["filas"], lambda a, b: b["alumnos"] - a["alumnos"], total=True)[0]

    def causas(x: Mapping[str, Any]) -> str:
        return " y ".join(c["con"] + " (" + ", ".join(c["bloques"]) + ")" for c in x["causas"][:2])

    nombre = "-" + f["numero"]
    base = "los alumnos de " + rep["curso"]
    cambios = len(rep.get("cambiosDesdeFoto") or [])
    if f["alumnos"] < 0.8 * promedio:
        inicio = (nombre + " tiene pocos alumnos (" + fmt(f["alumnos"] / r) + "; el promedio de la asignatura es "
                  + fmt(promedio / r) + "). ")
        if lleno is not f and pct(f) >= pct(lleno) + 5:
            return (inicio + "Es por choques: le chocaría al " + _t(pct(f)) + "% de " + base
                    + (", sobre todo con " + causas(f) if f["causas"] else "") + "; a -" + lleno["numero"]
                    + ", el más lleno, solo al " + _t(pct(lleno)) + "%.")
        if verdadero(busqueda_local):
            no_choques = ("No es por choques: le chocaría al " + _t(pct(f)) + "% de " + base + ", y a -"
                          + lleno["numero"] + ", el más lleno, al " + _t(pct(lleno)) + "%. ")
            if f["ventanas"] > lleno["ventanas"] + 0.05:
                return (inicio + no_choques + "Con la mejora local, cada alumno va al paralelo que le deja menos "
                        "ventanas: aquí tendrían " + fmt(f["ventanas"]) + " en promedio; en -" + lleno["numero"]
                        + ", " + fmt(lleno["ventanas"]) + ".")
            return (inicio + no_choques + "Tampoco lo explican las ventanas (" + fmt(f["ventanas"]) + " aquí, "
                    + fmt(lleno["ventanas"]) + " en -" + lleno["numero"] + "): la mejora local cambia a los alumnos "
                    "de a uno y, una vez concentrados en -" + lleno["numero"]
                    + ", ninguno gana moviéndose solo. Sin mejora local los paralelos quedan parejos.")
        return inicio + "No lo explican los choques ni las ventanas: " + (
            "el horario cambió desde que se generó la fotografía (" + _t(cambios)
            + (" paralelo movido" if cambios == 1 else " paralelos movidos")
            + "). Regénerala para recalcular el reparto." if cambios else
            "sin mejora local los alumnos se reparten parejo, así que probablemente el horario cambió desde la "
            "fotografía. Regénerala para recalcular el reparto.")
    if f["alumnos"] > 1.2 * promedio:
        inicio2 = (nombre + " tiene más alumnos que el promedio (" + fmt(f["alumnos"] / r) + " contra "
                   + fmt(promedio / r) + "). ")
        otros = [x for x in rep["filas"] if x is not f]
        otros_pct = min((pct(x) for x in otros), default=math.inf)
        if otros_pct >= pct(f) + 5:
            return (inicio2 + "Es por choques: en los otros paralelos chocarían más (al menos el " + _t(otros_pct)
                    + "% de " + base + ", contra el " + _t(pct(f)) + "% aquí).")
        if verdadero(busqueda_local):
            return (inicio2 + "Con la mejora local, los alumnos lo prefieren porque les deja menos ventanas: "
                    + fmt(f["ventanas"]) + " en promedio.")
        return inicio2 + ("El horario cambió desde que se generó la fotografía: regénerala para recalcular el reparto."
                          if cambios else "")
    return nombre + " tiene un reparto parejo con los demás paralelos de " + rep["curso"] + "."


__all__ = ["diagnostico_reparto", "por_que_reparto"]
