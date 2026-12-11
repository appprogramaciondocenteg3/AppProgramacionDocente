"""El resumen como texto, con coma decimal (``fmt``). Origen: PF_Todo.gs l. 2705-2741 y 2883-2889.

Se portan al motor para exportar el resumen (V-16) y para la línea de modo de la
fotografía regenerada (Sesión 13). La interfaz Angular dibuja sus tablas con las cifras
de ``armar_resumen``, no con estos textos. Los rótulos son los del original, letra por letra.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from motor.formato import fmt, texto_js
from motor.metricas.numeros import _dividir, _numero
from motor.objeto_js import verdadero


def _unir(valores: list[Any], separador: str) -> str:
    """``lista.join(sep)`` de JS: ``None`` (null/undefined) se escribe vacío."""
    return separador.join("" if v is None else texto_js(v) for v in valores)


def _campo(d: Mapping[str, Any], clave: str) -> str:
    """``String(d.clave)`` concatenado: una clave ausente (undefined) se escribe «undefined» (H3)."""
    return texto_js(d[clave]) if clave in d else "undefined"


def filas_resumen(res: Mapping[str, Any]) -> list[list[str]]:
    """Filas ``[rótulo, valor]`` de la tabla del resumen.

    Origen: PF_Todo.gs › pfFilasResumen_
    """
    return [
        ["Mejora local de ventanas", "sí" if verdadero(res.get("busquedaLocal")) else "no"],
        ["Alumnos con carga", fmt(res.get("alumnos"))],
        ["Alumnos con choque", fmt(res.get("alumnosConChoque")) + " (" + fmt(res.get("porcentajeConChoque")) + "%)"],
        ["Choques", fmt(res.get("choques"))],
        ["Ventanas por alumno", fmt(res.get("ventanasPorAlumno"))],
        ["Desbalance entre paralelos", fmt(res.get("desbalance")) + " alumnos"],
    ]


def distribucion_texto(p: Mapping[str, Any]) -> str:
    """Alumnos por paralelo de una asignatura: «15 · 5».

    Origen: PF_Todo.gs › pfDistribucionTexto_
    """
    return " · ".join(fmt(x.get("alumnos")) for x in p["paralelos"])


def bloques_texto(p: Mapping[str, Any]) -> str:
    """Bloques de un par de choques: «Lu 7 - 8, Ma 3 - 4».

    Origen: PF_Todo.gs › pfBloquesTexto_
    """
    return _unir([x.get("bloque") for x in p["bloques"]], ", ")


def texto_resumen(res: Mapping[str, Any]) -> str:
    """El resumen completo como texto (antes, el aviso cuando no se podía abrir el diálogo).

    Origen: PF_Todo.gs › pfTextoResumen_
    """
    t = "\n".join(f[0] + ": " + f[1] for f in filas_resumen(res))
    t += ("\n(cifras por semestre; desbalance = desviación promedio entre los paralelos de una asignatura, "
          + _campo(res, "asignaturasConVarios") + " asignaturas con 2 o más)")
    choques = res.get("choquesTop")
    if verdadero(choques) and len(choques):
        t += "\n\nChoques más conflictivos:\n" + "\n".join(
            "  " + _campo(p, "a") + " con " + _campo(p, "b") + " (" + bloques_texto(p) + "): "
            + fmt(p.get("alumnos")) + " alumnos" + (" · ambos de servicio" if verdadero(p.get("servicio")) else "")
            for p in choques)
    if len(res["peores"]):
        t += "\n\nMás desbalanceadas:\n" + "\n".join(
            "  " + _campo(p, "curso") + ": " + distribucion_texto(p) + " (desv. " + fmt(p.get("desviacion")) + ")"
            for p in res["peores"])
    return t


def texto_modo(info: Mapping[str, Any]) -> str:
    """Líneas del aviso de regeneración sobre el modo y sus efectos.

    ``info``: ``{busquedaLocal, ventanasPorAlumno, desbalance, replicas}``, con el
    desbalance en alumnos simulados (aquí se divide por ``replicas || 1``).

    Origen: PF_Todo.gs › pfTextoModo_
    """
    r = info.get("replicas") if verdadero(info.get("replicas")) else 1
    return ("Mejora local de ventanas: " + ("sí" if verdadero(info.get("busquedaLocal")) else "no") + "\n"
            + "Ventanas por alumno: " + fmt(info.get("ventanasPorAlumno")) + "\n"
            + "Desbalance entre paralelos de una asignatura: "
            + fmt(_dividir(_numero(info.get("desbalance")), _numero(r))) + " alumnos (desviación promedio)")
