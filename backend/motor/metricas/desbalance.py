"""Desbalance entre paralelos (R-MET-04) y los factores de la FO (R-MET-06).

La FO no se muestra en la app (V-12, [CONF Ignacio 2026-12-10]); se calcula igual porque
alimenta el resumen interno y la paridad de G-08.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from motor.config import config_por_defecto
from motor.formato import numero_js
from motor.metricas.modo import VENTANAS_V23, modo_ventanas_de_config, validar_ventana_ideal
from motor.metricas.numeros import _cuadrado, _dividir, _max_js, _numero, pow_js
from motor.objeto_js import clave_js, leer, verdadero

def _inscritos(ocupacion: Mapping[str, Any], paralelo: object) -> Any:
    """``ocupacion[p] || 0`` como double de JS. Un texto lanza ``TypeError`` (en JS concatenaría).

    Se pasa a ``float`` para que ``total`` se sume como en JS: con ``int`` de Python la
    suma pasado 2⁵³ sería exacta y daría otra cifra (revisión de la Sesión 6, H2).
    """
    v = leer(ocupacion, clave_js(paralelo))
    v = v if verdadero(v) else 0
    if isinstance(v, str):
        raise TypeError(f"ocupación de {paralelo!r} no es un número: {v!r}")
    return numero_js(v)


def desbalance_asignatura(paralelos: Sequence[object], ocupacion: Mapping[str, Any],
                          cv_ideal: object) -> dict[str, Any]:
    """σ poblacional de los inscritos entre los paralelos de una asignatura (R-MET-04).

    Con 0 o 1 paralelo, todo en 0. ``ideal = media · cvIdeal``. Las claves salen en el
    orden de JS, que es distinto en los dos casos.

    Origen: PF_Todo.gs › pfDesbalanceAsignatura_
    """
    n = len(paralelos)
    if n <= 1:
        return {"sigma": 0, "media": 0, "cv": 0, "total": 0, "ideal": 0, "paralelos": n}
    inscritos = []
    total: Any = 0
    for p in paralelos:
        v = _inscritos(ocupacion, p)
        inscritos.append(v)
        total += v
    media = _dividir(total, n)
    varianza = 0.0
    for v in inscritos:
        varianza += _cuadrado(v - media)
    varianza = varianza / n
    sigma = math.sqrt(varianza)
    return {
        "sigma": sigma, "media": media, "total": total, "paralelos": n,
        "cv": sigma / media if media > 0 else 0,
        "ideal": media * _numero(cv_ideal),
    }


def _cursos(catalogo: Mapping[str, Any], asignatura: object) -> Sequence[object]:
    """``catalogo.cursoParalelos[a] || []``."""
    lista = catalogo["cursoParalelos"].get(clave_js(asignatura))
    return lista if verdadero(lista) else []


def desbalance_promedio(catalogo: Mapping[str, Any], ocupacion: Mapping[str, Any]) -> float:
    """Promedio de σ solo entre las asignaturas con 2 o más paralelos (alumnos simulados).

    Origen: PF_Todo.gs › pfDesbalancePromedio_
    """
    suma: float = 0
    n = 0
    for a in catalogo["asignaturas"]:
        ps = _cursos(catalogo, a)
        if len(ps) < 2:
            continue
        suma += desbalance_asignatura(ps, ocupacion, 0)["sigma"]
        n += 1
    return suma / n if n else 0


def _campo(cfg: Mapping[str, Any], clave: str) -> float:
    """``cfg[clave]`` como número de JS: ausente (undefined) → NaN; ``None`` (null) → 0."""
    return _numero(cfg[clave]) if clave in cfg else math.nan


def razones(catalogo: Mapping[str, Any], ocupacion: Mapping[str, Any], estado: Mapping[str, Any],
            config: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Los dos factores de la FO y su producto (R-MET-06). La app no la muestra (V-12).

    ``ratioVentana`` usa ``ventanaIdeal`` tal cual, no ``umbral_ventana``: con ``""``,
    0 o negativo el divisor es 1e-6 [OBS]. Con ``config["modoVentanas"] == "v23"`` (RC3) la
    ventana ideal se valida (``VentanaIdealInvalida`` si no es un número de al menos 1); el
    estado debe venir calculado en el mismo modo.

    Origen: PF_Todo.gs › pfRazones_
    """
    cfg = config if verdadero(config) else config_por_defecto()
    cv_ideal, alfa, v_ideal = _campo(cfg, "cvIdeal"), _campo(cfg, "alfa"), _campo(cfg, "ventanaIdeal")
    if modo_ventanas_de_config(cfg) == VENTANAS_V23:
        v_ideal = float(validar_ventana_ideal(cfg.get("ventanaIdeal")))
    suma_real: float = 0
    suma_ideal: float = 0
    for a in catalogo["asignaturas"]:
        d = desbalance_asignatura(_cursos(catalogo, a), ocupacion, cv_ideal)
        suma_real += d["sigma"]
        suma_ideal += d["ideal"]
    n = len(catalogo["asignaturas"]) or 1
    desbalance_real = suma_real / n
    desbalance_ideal = suma_ideal / n
    ratio_desbalance = pow_js(_dividir(desbalance_real, _max_js(desbalance_ideal, 1e-6)), alfa)
    ratio_ventana = _dividir(_numero(estado["totVentana"]),
                             _max_js(_numero(estado["conCarga"]) * v_ideal, 1e-6))
    return {
        "ratioDesbalance": ratio_desbalance,
        "ratioVentana": ratio_ventana,
        "foTotal": ratio_desbalance * ratio_ventana,
        "choques": estado["totChoques"],
        "conCarga": estado["conCarga"],
    }
