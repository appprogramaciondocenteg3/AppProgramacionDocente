"""Simulación de la predicción: un alumno, un ingreso y una réplica completa.

Reproduce el original tal cual, rarezas incluidas (specs/prediccion/SPEC.md): el
nivel del alumno se calcula en la primera réplica y queda guardado en él; un
``opt_faltantes`` decimal agrega un optativo más; el ``%`` y las comparaciones con
parámetros siguen las reglas de JS.

Origen: Prediccion.gs › simularAlumno_, simularIngreso_, cursandoEnMalla_,
contarMaxReal_ y el cuerpo del bucle de réplicas de ejecutarPrediccion_ (l. 136-154).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, MutableMapping
from dataclasses import dataclass, field
from typing import Any

from motor.formato import numero_js, redondear_js, texto_js
from motor.objeto_js import PROTOTIPO, igual_estricto, ordenar_claves, verdadero
from motor.prediccion.incompatibles import Incompatibles, choca_con_tomados
from motor.timsort_v8 import ordenar_v8_completo

Generador = Callable[[], float]


@dataclass
class Tomados:
    """Lo que toma un alumno simulado: en JS, el arreglo ``tomados`` con sus propiedades.

    ``via_hom`` (siglas tomadas como reemplazo de un HOM, conjunto ordenado) y
    ``reprobados`` (claves de su malla que cursa ahora y reprueba) son ``None`` en la
    fila de un alumno sin carrera (``[]`` sin propiedades) y ``reprobados`` también en
    un ingreso.
    """

    siglas: list[str] = field(default_factory=list)
    via_hom: dict[str, None] | None = None
    reprobados: list[str] | None = None


def _min_js(a: float, b: float) -> float:
    """``Math.min(a, b)``: con un NaN da NaN."""
    if math.isnan(a) or math.isnan(b):
        return math.nan
    return a if a <= b else b


def _max_js(a: float, b: float) -> float:
    """``Math.max(a, b)``: con un NaN da NaN."""
    if math.isnan(a) or math.isnan(b):
        return math.nan
    return a if a >= b else b


def _o_cero(x: float | None) -> float:
    """``x || 0`` de JS: ``undefined``, 0 y ``NaN`` dan 0 (en Python, ``nan or 0`` da ``nan``)."""
    return x if verdadero(x) else 0


def _es_impar(semestre: float) -> bool:
    """``semestre % 2 === 1`` de JS (el resto lleva el signo del dividendo)."""
    return math.isfinite(semestre) and math.fmod(semestre, 2) == 1


def _ordenar_prioridad(disponibles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """``sort((a, b) => b.prioridad - a.prioridad)``: estable, de mayor a menor.

    Con prioridades finitas el comparador es un orden y basta ``sorted``; con infinitos
    (un semestre «Infinity») puede dar ``NaN`` y se usa el TimSort de V8.
    """
    if all(math.isfinite(d["prioridad"]) for d in disponibles):
        return sorted(disponibles, key=lambda d: -d["prioridad"])
    return ordenar_v8_completo(disponibles, lambda a, b: b["prioridad"] - a["prioridad"])


def _nivel(al: MutableMapping[str, Any], malla: Mapping[str, Any], cursando: Mapping[str, str]) -> None:
    """Último semestre de la malla que cubre con lo aprobado más lo que cursa (+0,5)."""
    por_sem: dict[float, float] = {}
    avance = 0
    for clave, ramo in malla.items():
        if clave.startswith("OPT_"):
            continue
        por_sem[ramo["semestre"]] = por_sem.get(ramo["semestre"], 0) + ramo["creditos"]
        if clave not in al["noAprobadas"] or clave in cursando:
            avance += ramo["creditos"]
    acum, nivel = 0, 0
    for sem in sorted(por_sem):
        acum += por_sem[sem]
        if acum <= avance + 0.5:
            nivel = sem
        else:
            break
    al["nivel"] = nivel


def simular_alumno(al: MutableMapping[str, Any], malla: Mapping[str, Any], cursos: Mapping[str, Any],
                   homol: Mapping[str, list[str]], ruido: Mapping[str, float], rnd: Generador,
                   ausentes: MutableMapping[str, int], parametros: Mapping[str, Any],
                   inc: Incompatibles) -> Tomados:
    """Un alumno en una réplica: aprueba o reprueba lo que cursa, arma sus disponibles
    por prioridad y toma hasta ``MAX_CREDITOS``.

    Guarda ``al["nivel"]`` la primera vez; suma en ``ausentes`` las claves pendientes que
    no están en su malla y en ``inc.saltados`` lo que posterga por choques.

    Origen: Prediccion.gs › simularAlumno_
    """
    C = parametros
    pendientes: dict[str, None] = dict.fromkeys(al["noAprobadas"])

    # 1. Lo que cursa: clave de su malla → curso que realmente toma
    cursando: dict[str, str] = {}
    for cod in al["cursando"]:
        if cod in pendientes:
            cursando.setdefault(cod, cod)
        elif cod in homol:
            for oficial in homol[cod]:
                if oficial in pendientes and oficial not in cursando:
                    cursando[oficial] = cod
                    break

    # 2. Aprueba o reprueba lo que cursa
    reprobados: list[str] = []
    for clave, real in cursando.items():
        ramo = malla.get(clave)
        if ramo is None:
            continue
        prob = ramo["prob"]
        r = _o_cero(ruido.get(clave))
        if verdadero(C["PROB_DEL_CURSO_REAL"]) and real != clave and real in cursos:
            prob = cursos[real]["prob"]
            r = _o_cero(ruido.get(real))
        p = _min_js(1, _max_js(0, prob + r))
        if rnd() <= p:
            pendientes.pop(clave, None)
        else:
            reprobados.append(clave)

    if "nivel" not in al:
        _nivel(al, malla, cursando)

    # 3. Optativos que le faltan, descontando los que ya cursa
    en_curso = sum(1 for c in al["cursando"] if c.startswith(C["PREFIJO_OPTATIVO_EN_CURSO"]))
    faltan = _min_js(numero_js(C["N_OPTATIVOS"]), _max_js(0, numero_js(al["optativos"]) - en_curso))
    i = 0
    while i < faltan:
        pendientes["OPT_4CR_" + texto_js(i)] = None
        i += 1

    # 4. Disponibles: se dictan y tienen los prerrequisitos aprobados
    tope = C["SEMESTRE_TOPE"]
    ruido_prioridad = numero_js(C["RUIDO_PRIORIDAD"])
    peso = numero_js(C["PESO_PRERREQ"])
    disponibles: list[dict[str, Any]] = []
    for clave in pendientes:
        ramo = malla.get(clave)
        if ramo is None:
            ausentes[clave] = ausentes.get(clave, 0) + 1
            continue
        if not ramo["seDicta"]:
            continue
        if any(r in pendientes for r in ramo["prereqs"]):
            continue
        alternativas = ramo["alternativas"]
        if (alternativas and verdadero(C["RESTRINGIR_HOM_ADELANTO"])
                and not igual_estricto(_es_impar(ramo["semestre"]), C["PERIODO_IMPAR"])
                and ramo["semestre"] > al["nivel"]):
            continue
        sigla, creditos = clave, ramo["creditos"]
        if alternativas:
            sigla = alternativas[math.floor(rnd() * len(alternativas))]
            if sigla in cursos:
                creditos = cursos[sigla]["creditos"]
        base = (tope - ramo["semestre"]) + peso * ramo["veces"]
        disponibles.append({
            "sigla": sigla,
            "hom": len(alternativas) > 0,
            "creditos": creditos,
            "prioridad": base * (1 + (rnd() * 2 - 1) * ruido_prioridad),
        })
    disponibles = _ordenar_prioridad(disponibles)

    # 5. Toma en orden de prioridad
    maximo = numero_js(C["MAX_CREDITOS"])
    tomados = Tomados(siglas=[], via_hom={}, reprobados=reprobados)
    total = 0
    for r in disponibles:
        if r["sigla"] in tomados.siglas:
            continue
        if choca_con_tomados(r["sigla"], tomados.siglas, inc):
            continue
        if total + r["creditos"] > maximo:
            continue
        tomados.siglas.append(r["sigla"])
        if r["hom"]:
            tomados.via_hom[r["sigla"]] = None
        total += r["creditos"]
    return tomados


def simular_ingreso(malla: Mapping[str, Any], cursos: Mapping[str, Any], rnd: Generador,
                    parametros: Mapping[str, Any], inc: Incompatibles) -> Tomados:
    """Alumno nuevo: toma los ramos de 1.er semestre de su malla que se ofrecen.

    Origen: Prediccion.gs › simularIngreso_
    """
    maximo = numero_js(parametros["MAX_CREDITOS"])
    tomados = Tomados(siglas=[], via_hom={}, reprobados=None)
    total = 0
    for clave, ramo in malla.items():
        if ramo["semestre"] != 1 or not ramo["seDicta"] or clave.startswith("OPT_"):
            continue
        sigla, cr = clave, ramo["creditos"]
        if ramo["alternativas"]:
            sigla = ramo["alternativas"][math.floor(rnd() * len(ramo["alternativas"]))]
            if sigla in cursos:
                cr = cursos[sigla]["creditos"]
        if choca_con_tomados(sigla, tomados.siglas, inc):
            continue
        if sigla in tomados.siglas or total + cr > maximo:
            continue
        tomados.siglas.append(sigla)
        if ramo["alternativas"]:
            tomados.via_hom[sigla] = None
        total += cr
    return tomados


def cursando_en_malla(al: Mapping[str, Any], homol: Mapping[str, list[str]]) -> dict[str, None]:
    """Claves de su malla que cursa ahora, resolviendo homologaciones (conjunto ordenado).

    Origen: Prediccion.gs › cursandoEnMalla_
    """
    pendientes = set(al["noAprobadas"])
    res: dict[str, None] = {}
    for cod in al["cursando"]:
        if cod in pendientes:
            res[cod] = None
            continue
        for oficial in homol.get(cod, ()):
            if oficial in pendientes and oficial not in res:
                res[oficial] = None
                break
    return res


def contar_max_real(mallas: Mapping[str, Any], homol: Mapping[str, list[str]],
                    alumnos: list[Mapping[str, Any]]) -> dict[str, int]:
    """Sigla → alumnos que podrían tomarla con su propia clave (pendiente y cada
    prerrequisito aprobado o en curso). Techo de «Total sin HOM».

    Origen: Prediccion.gs › contarMaxReal_
    """
    conteo: dict[str, int] = {}
    for al in alumnos:
        if not al["carrera"] or al["carrera"] not in mallas:
            continue
        malla = mallas[al["carrera"]]
        pendientes = dict.fromkeys(al["noAprobadas"])
        cursando = cursando_en_malla(al, homol)
        for clave in pendientes:
            ramo = malla.get(clave)
            if ramo is None or not all(p not in pendientes or p in cursando for p in ramo["prereqs"]):
                continue
            conteo[clave] = conteo.get(clave, 0) + 1
    return conteo


def simular_replica(alumnos: list[MutableMapping[str, Any]], lectura: Mapping[str, Any],
                    parametros: Mapping[str, Any], inc: Incompatibles, rnd: Generador,
                    ausentes: MutableMapping[str, int]) -> tuple[list[Tomados], list[str | None]]:
    """Una réplica: ruido por clave, cada alumno y cada ingreso de primer año.

    ``lectura`` es lo que devuelve ``leer_mallas``. El generador ``rnd`` sigue de una
    réplica a la siguiente (lo crea quien llama con ``mulberry32(SEMILLA)``). Devuelve
    las filas y la malla de cada fila.

    Origen: Prediccion.gs › ejecutarPrediccion_ (cuerpo del bucle de réplicas, l. 136-154)
    """
    C = parametros
    mallas, cursos, homol = lectura["mallas"], lectura["cursos"], lectura["homolMap"]
    ruido_prob = numero_js(C["RUIDO_PROB"])
    ruido = {clave: (rnd() * 2 - 1) * ruido_prob for clave in lectura["todasClaves"]}
    filas: list[Tomados] = []
    carreras: list[str | None] = []
    for al in alumnos:
        if al["carrera"]:
            filas.append(simular_alumno(al, mallas[al["carrera"]], cursos, homol, ruido, rnd,
                                        ausentes, C, inc))
        else:
            filas.append(Tomados())
        carreras.append(al["carrera"])
    for carrera, valor in ordenar_claves(C["INGRESOS"]).items():
        n = numero_js(valor)
        n = _max_js(0, redondear_js(0 if math.isnan(n) else n))
        if not verdadero(n):
            continue
        if carrera not in mallas:
            if carrera in PROTOTIPO:  # mallas["constructor"] es una función: for…of falla en JS
                raise TypeError(f"mallas[{carrera!r}] is not iterable")
            continue
        i = 0
        while i < n:
            filas.append(simular_ingreso(mallas[carrera], cursos, rnd, C, inc))
            carreras.append(carrera)
            i += 1
    return filas, carreras
