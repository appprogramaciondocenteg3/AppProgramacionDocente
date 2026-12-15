"""Lectura de MALLAS y ALUMNOS para la predicción, desde las filas de cada hoja.

Recibe las filas como las da ``getValues()`` (fila 0 = encabezados); la API las arma
desde el XLSX (Sesión 13a). Reproduce el original tal cual, rarezas incluidas
(specs/prediccion/SPEC.md).

Origen: Prediccion.gs › leerMallas_, leerAlumnos_, carreraDe_ y las utilidades
indiceColumnas_, texto_, numero_ y lista_.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any

from motor.formato import numero_js, recortar_js, texto_js
from motor.objeto_js import leer, ordenar_claves, verdadero
from motor.prediccion.parametros import CARRERAS, PRERREQ_OPTATIVO

# Prefijo que acepta parseFloat de JS (tras quitar los espacios del inicio).
_PARSE_FLOAT = re.compile(r"[+-]?(?:Infinity|\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)", re.ASCII)
_MARCAS = re.compile("[̀-ͯ]")

MALLAS_COLUMNAS = ("Clave", "Cr.", "Pre-requisitos", "Semestre", "Homologaciones", "SeDicta?",
                   "Se Dicta Homologable?", "Carrera", "prob_aprob")
ALUMNOS_COLUMNAS = ("carrera", "codigo", "claves_cursando", "claves_no_aprobadas", "opt_faltantes")


def _celda(fila: Sequence[Any], i: int) -> Any:
    """``fila[i]``: ``None`` (undefined) si la fila es más corta."""
    return fila[i] if 0 <= i < len(fila) else None


def _es_numero(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def texto_(v: object) -> str:
    """``String(v).trim()``; ``None`` da ``""``. Origen: Prediccion.gs › texto_"""
    return "" if v is None else recortar_js(texto_js(v))


def parse_float_js(s: str) -> float:
    """``parseFloat`` de JS: el prefijo numérico más largo; ``NaN`` si no hay."""
    m = _PARSE_FLOAT.match(recortar_js(s))
    if m is None:
        return math.nan
    return float(m.group(0))  # float() de Python también lee «Infinity»


def numero_(v: object, por_defecto: Any) -> Any:
    """Un número de la hoja pasa tal cual; un texto, con la primera coma cambiada por
    punto, por ``parseFloat`` (``"4abc"`` → 4); vacío o no numérico, ``por_defecto``.

    Origen: Prediccion.gs › numero_
    """
    if _es_numero(v):
        return v
    s = texto_(v).replace(",", ".", 1)
    if s == "":
        return por_defecto
    n = parse_float_js(s)
    return por_defecto if math.isnan(n) else n


def lista_(v: object) -> list[str]:
    """Texto separado por comas, sin espacios ni vacíos. Origen: Prediccion.gs › lista_"""
    return [p for p in (recortar_js(x) for x in texto_(v).split(",")) if p]


def indice_columnas(encabezados: Sequence[Any], nombres: Sequence[str], hoja: str) -> dict[str, int]:
    """Posición de cada columna por su encabezado; ``ValueError`` si falta una.

    Origen: Prediccion.gs › indiceColumnas_
    """
    limpios = [texto_(e) for e in encabezados]
    idx: dict[str, int] = {}
    for n in nombres:
        if n not in limpios:
            raise ValueError(f'La hoja "{hoja}" no tiene la columna "{n}" en la fila 1.')
        idx[n] = limpios.index(n)
    return idx


def leer_mallas(datos: Sequence[Sequence[Any]], parametros: Mapping[str, Any]) -> dict[str, Any]:
    """MALLAS → mallas por carrera, homologaciones, claves, cursos, etiquetas y reemplazos fuera.

    - ``mallas``: ``{carrera: {clave: ramo}}``; cada ramo, ``creditos, semestre, prereqs,
      estado, seDicta, alternativas, prob, veces``. Una clave repetida en una malla solo
      suma prerrequisitos. Cada malla termina con ``OPT_4CR_0 … OPT_4CR_(N_OPTATIVOS−1)``.
    - ``homolMap``: código cursado → claves oficiales. ``todasClaves``: dict usado como
      conjunto ordenado. ``cursos``: créditos y probabilidad de la primera fila de cada clave.
    - ``etiquetas``: filas SI (una vez por carrera y clave). ``altsFuera``: reemplazos HOM
      que no están en MALLAS, como ``"MAT2003 (de MAT1002)"``.

    Origen: Prediccion.gs › leerMallas_
    """
    if not datos:
        raise TypeError("Cannot read properties of undefined")
    tope = parametros["SEMESTRE_TOPE"]
    col = indice_columnas(datos[0], MALLAS_COLUMNAS, "MALLAS")
    c = lambda f, n: _celda(f, col[n])  # noqa: E731

    mallas: dict[str, dict[str, dict[str, Any]]] = {}
    homol: dict[str, list[str]] = {}
    todas: dict[str, None] = {}
    cursos: dict[str, dict[str, Any]] = {}
    etiquetas: list[dict[str, Any]] = []
    vistas_si: set[str] = set()

    for f in datos[1:]:
        clave = texto_(c(f, "Clave"))
        carrera = texto_(c(f, "Carrera")).upper()
        if not clave or not carrera:
            continue
        malla = mallas.setdefault(carrera, {})
        prereqs = lista_(c(f, "Pre-requisitos"))
        if clave in malla:
            r = malla[clave]
            for p in prereqs:
                if p not in r["prereqs"]:
                    r["prereqs"].append(p)
        else:
            estado = texto_(c(f, "SeDicta?")).upper()
            malla[clave] = {
                "creditos": numero_(c(f, "Cr."), 0),
                "semestre": numero_(c(f, "Semestre"), tope),
                "prereqs": prereqs,
                "estado": estado,
                "seDicta": False,
                "alternativas": lista_(c(f, "Se Dicta Homologable?")) if estado == "HOM" else [],
                "prob": numero_(c(f, "prob_aprob"), 1),
                "veces": 0,
            }
        todas[clave] = None
        if texto_(c(f, "SeDicta?")).upper() == "SI" and carrera + "|" + clave not in vistas_si:
            vistas_si.add(carrera + "|" + clave)
            etiquetas.append({"clave": clave, "carrera": carrera, "sem": numero_(c(f, "Semestre"), tope)})
        if clave not in cursos:
            cursos[clave] = {"creditos": numero_(c(f, "Cr."), 0), "prob": numero_(c(f, "prob_aprob"), 1)}
        for h in lista_(c(f, "Homologaciones")):
            oficiales = homol.setdefault(h, [])
            if clave not in oficiales:
                oficiales.append(clave)

    orden = list(ordenar_claves(mallas))   # Object.keys(mallas)
    dictados = {clave for car in orden for clave, r in mallas[car].items() if r["estado"] == "SI"}

    alts_fuera: dict[str, None] = {}
    for car in orden:
        for clave, r in mallas[car].items():
            if r["estado"] != "HOM":
                continue
            for a in r["alternativas"]:
                if a not in todas:
                    alts_fuera[f"{a} (de {clave})"] = None

    n_opt = parametros["N_OPTATIVOS"]
    for car in orden:
        malla = mallas[car]
        for r in malla.values():
            r["alternativas"] = [a for a in r["alternativas"] if a in dictados]
            r["seDicta"] = r["estado"] == "SI" or len(r["alternativas"]) > 0
        dependientes: dict[str, dict[str, None]] = {}
        for clave, r in malla.items():
            for p in r["prereqs"]:
                dependientes.setdefault(p, {})[clave] = None
        for clave, r in malla.items():
            r["veces"] = len(dependientes[clave]) if clave in dependientes else 0
        req = list(PRERREQ_OPTATIVO.get(car, ()))
        i = 0
        while _menor_js(i, n_opt):
            k = "OPT_4CR_" + texto_js(i)
            malla[k] = {
                "creditos": parametros["CREDITOS_OPTATIVO"], "semestre": tope, "prereqs": list(req),
                "estado": "SI", "seDicta": True, "alternativas": [], "prob": 1, "veces": 0,
            }
            todas[k] = None
            i += 1
    if not etiquetas:
        raise ValueError("MALLAS no tiene asignaturas marcadas SI.")
    return {"mallas": ordenar_claves(mallas), "homolMap": homol, "todasClaves": todas, "cursos": cursos,
            "etiquetas": etiquetas, "altsFuera": list(alts_fuera)}


def _menor_js(a: float, b: object) -> bool:
    """``a < b`` de JS con ``b`` de la configuración (``None`` vale 0, texto por ``Number``)."""
    return a < numero_js(b)


def carrera_de(nombre: str, plan: str) -> str | None:
    """Carrera y plan de ALUMNOS → código de malla, o ``None``.

    Quita las marcas diacríticas (NFD) y pasa a mayúsculas; gana la primera regla que
    calza en cualquier parte del nombre.

    Origen: Prediccion.gs › carreraDe_
    """
    n = _MARCAS.sub("", unicodedata.normalize("NFD", nombre)).upper()
    for codigo, patron, plan_regla in CARRERAS:
        if plan_regla and plan_regla != plan:
            continue
        if patron.search(n):
            return codigo
    return None


def _contar(d: dict[str, Any], k: str) -> None:
    """``d[k] = (d[k] || 0) + 1`` sobre un objeto de JS (claves del prototipo incluidas)."""
    if k == "__proto__":
        return  # JS asigna el prototipo (se ignora con un número): no queda como clave propia
    actual = leer(d, k)
    if not verdadero(actual):
        d[k] = 1
    elif isinstance(actual, str):
        d[k] = actual + "1"
    else:
        d[k] = actual + 1


def leer_alumnos(datos: Sequence[Sequence[Any]], mallas: Mapping[str, Any]) -> dict[str, Any]:
    """ALUMNOS → alumnos (``carrera, cursando, noAprobadas, optativos``) y conteos por carrera.

    Salta las filas sin carrera, sin no aprobadas y sin cursando. Lo que cursa queda sin
    el último ``-…`` (``"FIN100-14-2"`` → ``"FIN100-14"``). Una carrera sin malla queda
    en ``None`` y cuenta en ``sinCarrera`` con su nombre (o «(vacía)»).

    Origen: Prediccion.gs › leerAlumnos_
    """
    if not datos:
        raise TypeError("Cannot read properties of undefined")
    col = indice_columnas(datos[0], ALUMNOS_COLUMNAS, "ALUMNOS")
    alumnos: list[dict[str, Any]] = []
    por_carrera: dict[str, Any] = {}
    sin_carrera: dict[str, Any] = {}
    for f in datos[1:]:
        nombre = texto_(_celda(f, col["carrera"]))
        no_aprob = lista_(_celda(f, col["claves_no_aprobadas"]))
        cursando_raw = lista_(_celda(f, col["claves_cursando"]))
        if not nombre and not no_aprob and not cursando_raw:
            continue
        carrera = carrera_de(nombre, texto_(_celda(f, col["codigo"])))
        if carrera and carrera not in mallas:
            carrera = None
        if carrera:
            _contar(por_carrera, carrera)
        else:
            _contar(sin_carrera, nombre or "(vacía)")
        cursando = []
        for cod in cursando_raw:
            partes = cod.split("-")
            cursando.append("-".join(partes[:-1]) if len(partes) > 1 else cod)
        alumnos.append({
            "carrera": carrera,
            "cursando": cursando,
            "noAprobadas": no_aprob,
            "optativos": numero_(_celda(f, col["opt_faltantes"]), 0),
        })
    return {"alumnos": alumnos, "porCarrera": ordenar_claves(por_carrera),
            "sinCarrera": ordenar_claves(sin_carrera)}
