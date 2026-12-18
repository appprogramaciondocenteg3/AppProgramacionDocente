"""Profesores del escenario: el de cada actividad, la carga y los casos dudosos (Sesión 13f).

Traduce ``motor.profesor_actividad`` (V-10, RC5) y ``motor.carga`` (V-19, RC6) a lo que muestra la
API. Sin reglas de negocio. specs/escenario-profesores/SPEC.md.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.escenarios.consultas import admitido
from app.escenarios.modelo import Escenario
from motor.carga import carga_profesores
from motor.diagnosticos import directorio_por_nombre, siglas_por_tipo, tipo_profesor
from motor.profesor_actividad import Tabla, casos_dudosos, profesores_por_actividad
from motor.recursos import sigla_de_profesor

CLAVE_HORAS = "horasPorBloque"  # de la configuración del escenario; sin valor por defecto (RC6, pregunta 1)
_HOJA = "ProfesoresPorActividad"


@admitido
def actividades(e: Escenario) -> list[dict[str, Any]]:
    """``[{paralelo, actividad, profesores, origen}]``, en el orden de ``profesores_por_actividad``."""
    por_paralelo = profesores_por_actividad(e.catalogo, e.config_motor.get("horasMallas"), e.tabla_profesores)
    return [{"paralelo": p, "actividad": a, "profesores": c["profesores"], "origen": c["origen"]}
            for p, acts in por_paralelo.items() for a, c in acts.items()]


def _dudosos(e: Escenario) -> list[dict[str, Any]]:
    return casos_dudosos(e.catalogo, e.config_motor.get("horasMallas"), e.tabla_profesores)


@admitido
def dudosos(e: Escenario) -> list[dict[str, Any]]:
    """Los casos dudosos con la grilla y la tabla de ahora."""
    return _dudosos(e)


def horas_por_bloque(e: Escenario) -> float | None:
    valor: float | None = e.configuracion.get(CLAVE_HORAS)
    return valor


@admitido
def carga(e: Escenario) -> list[dict[str, Any]]:
    """La carga de cada profesor con su sigla y su tipo. Sin ``horasPorBloque``, ``horas`` es ``None``:
    los bloques no dependen de ese valor y se calculan con 1."""
    horas = horas_por_bloque(e)
    filas = carga_profesores(e.catalogo, e.config_motor.get("horasMallas"), e.tabla_profesores,
                             horas_por_bloque=1 if horas is None else horas)
    rec = e.recursos
    directorio, siglas = directorio_por_nombre(e.datos.get("directorio")), siglas_por_tipo(e.grilla)
    return [{**f, "sigla": sigla_de_profesor(rec, f["profesor"]),
             "tipo": tipo_profesor(f["profesor"], directorio, rec, siglas),
             "horas": None if horas is None else f["horas"]} for f in filas]


# --- La importación ---


def avisos_importacion(e: Escenario) -> list[dict[str, Any]]:
    """Los casos dudosos de lo importado como avisos del informe (advertencias).

    La celda es la de la primera clase del paralelo o, para ``tabla_sin_clases``, la de la fila de la
    hoja. ``tabla_sin_clases`` no se repite para un paralelo que la 13a ya avisó (``paralelo_sin_clases``).
    """
    informe = e.importacion["informe"]
    hoja = next((h["hoja"] for h in informe["hojas"] if h["hoja"].casefold() == _HOJA.casefold()), _HOJA)
    ya_avisados = {a["texto"] for a in informe["avisos"] if a["codigo"] == "paralelo_sin_clases"}
    celda_clase: dict[str, str] = {}
    for x in e.datos["clases"]:
        celda_clase.setdefault(x["paralelo"], x["celda"])
    celda_fila: dict[tuple[str, str], str] = {}
    for f in e.datos.get("profesores_por_actividad") or []:
        celda_fila.setdefault((f["paralelo"], f["actividad"]), f["celda"])
    salida = []
    for c in _dudosos(e):  # sin @admitido: crear da el 422 con la celda
        if c["codigo"] == "tabla_sin_clases":
            if c["paralelo"] in ya_avisados:
                continue
            donde, celda = hoja, celda_fila.get((c["paralelo"], c["actividad"]), "")
        else:
            donde, celda = "HorariosYSalas", celda_clase.get(c["paralelo"], "")
        salida.append({"nivel": "advertencia", "codigo": c["codigo"], "hoja": donde, "celda": celda,
                       "mensaje": c["texto"], "texto": c["paralelo"]})
    return salida


# --- La pila de deshacer guarda solo lo que cambió de la tabla ---


def tabla_antes(antes: Tabla | None, despues: Tabla | None) -> dict[str, Any]:
    """Lo que guarda la pila para volver de ``despues`` a ``antes``: las celdas que cambiaron, con su
    valor de antes (``None`` si no estaba). Entera, cada corrección guardaría la tabla de la hoja."""
    a, d = antes or {}, despues or {}
    claves = [(p, x) for p, acts in d.items() for x in acts] + [(p, x) for p, acts in a.items() for x in acts]
    celdas: list[list[Any]] = []
    for p, x in dict.fromkeys(claves):
        previa = (a.get(p) or {}).get(x)
        if previa != (d.get(p) or {}).get(x):
            celdas.append([p, x, previa])
    return {"sinTabla": antes is None, "celdas": celdas}


def volver_tabla(guardada: Mapping[str, Any], actual: Tabla | None) -> Tabla | None:
    """El inverso de ``tabla_antes``: la tabla de antes, a partir de la de ahora."""
    if guardada["sinTabla"]:
        return None
    tabla = {p: dict(acts) for p, acts in (actual or {}).items()}
    celdas: Sequence[Sequence[Any]] = guardada["celdas"]
    for p, x, previa in celdas:
        acts = tabla.setdefault(p, {})
        if previa is None:
            acts.pop(x, None)
        else:
            acts[x] = previa
        if not acts:
            del tabla[p]
    return tabla
