"""Lo que el filtro de asignaturas y paralelos (R-CAT-02) dejó fuera, para avisarlo.

Funciones puras de PF_Io (Sesión 13b2; specs/escenario-consultas/SPEC.md). El modo de la
normalización es el del catálogo (Sesión RC1b).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo.modo import normalizacion_de
from motor.catalogo.normalizacion import ParaleloInvalido, texto
from motor.formato import cortar_js, orden_utf16_js, texto_js
from motor.objeto_js import clave_js, indice_js, leer, ordenar_claves, ordenar_v8, recorrer_js, verdadero

_NUMERO_FINAL = re.compile(r"-[^-]*\Z")  # /-[^-]*$/


def _o_vacio(d: Mapping[str, Any], clave: str) -> Any:
    """``d.clave || {}``."""
    v = d.get(clave)
    return v if verdadero(v) else {}


def _cadena(d: Mapping[str, Any], clave: str) -> str:
    """``"" + d.clave``; si falta, «undefined»."""
    return texto_js(d[clave]) if clave in d else "undefined"


def nota_excluida(config: Mapping[str, Any], excluida: Mapping[str, Any]) -> str:
    """Por qué una celda de ``catalogo["excluidas"]`` no entra en la simulación.

    Origen: PF_Todo.gs › pfNotaExcluida_
    """
    t = excluida["texto"]
    if excluida["motivo"] == "paralelo":
        nombre = leer(_o_vacio(config, "nombresAsignaturas"), clave_js(excluida.get("curso")))
        return (t + (" (" + nombre + ")" if verdadero(nombre) else "") + " no está en " + _cadena(config, "hojaCursos")
                + " (columna " + _cadena(config, "columnaParaleloCursos")
                + "): quizás no se dicte. No se considera en la simulación de choques.")
    hoja = config.get("hojaAsignaturasUsada")
    return (t + " no está en " + (hoja if verdadero(hoja) else "la lista de asignaturas")
            + ": no se considera en la simulación de choques.")


def demanda_sin_paralelo(datos_matricula: Sequence[Any], catalogo: Mapping[str, Any],
                         config: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Asignaturas de la lista del semestre sin ningún paralelo en el horario, y cuántos alumnos
    simulados las piden: ``[{curso, pedidos, paralelosFuera}]``, la más pedida primero.

    ``datos_matricula``: la matriz de PREDICCION con su encabezado. ``paralelosFuera``: los
    que están en la grilla y no en CursosYProfes. ``[]`` si no hay lista del semestre. En
    ``"v09"``, una sigla inválida se salta (la informa ``fotografia.siglas_invalidas``).

    Origen: PF_Todo.gs › pfDemandaSinParalelo_
    """
    semestre = config.get("asignaturasSemestre")
    if not verdadero(semestre) or not len(semestre):  # type: ignore[arg-type]
        return []
    lista = {clave_js(a): True for a in semestre}  # type: ignore[union-attr]
    norm = normalizacion_de(catalogo)
    corregir = verdadero(config.get("corregirSiglasConGuion"))
    en_catalogo = catalogo["setAsignaturas"]
    pedidos: dict[str, int] = {}
    for fila in recorrer_js(datos_matricula)[1:]:
        vistos: dict[str, bool] = {}
        for materia in texto(indice_js(fila if verdadero(fila) else [], 1)).split(","):
            try:
                curso = norm.curso_matricula(materia, lista, corregir)
            except ParaleloInvalido:
                continue
            if (not curso or verdadero(leer(vistos, curso)) or not verdadero(leer(lista, curso))
                    or verdadero(leer(en_catalogo, curso))):
                continue
            vistos[curso] = True
            pedidos[curso] = pedidos.get(curso, 0) + 1
    descartados: dict[str, dict[str, bool]] = {}
    for e in catalogo.get("excluidas") or []:
        if e["motivo"] == "paralelo":
            descartados.setdefault(e["curso"], {})[e["paralelo"]] = True
    salida = [{"curso": k, "pedidos": pedidos.get(k, 0),
               "paralelosFuera": sorted(descartados.get(k, {}), key=orden_utf16_js)}
              for k in ordenar_claves(lista) if not verdadero(leer(en_catalogo, k))]
    return ordenar_v8(salida, lambda x, y: (y["pedidos"] - x["pedidos"])
                      or (-1 if orden_utf16_js(x["curso"]) < orden_utf16_js(y["curso"]) else 1), total=True)


def datos_filtro_asignaturas(config: Mapping[str, Any], catalogo: Mapping[str, Any],
                             sin_paralelo: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """Los datos del aviso sobre el filtro de asignaturas; ``None`` si no hay lista del semestre.

    ``{hoja, asignaturas, fuera, dudosos: [{curso, numeros, paralelos}], sinParalelo}``:
    ``asignaturas``, cuántas tienen paralelos en el horario; ``fuera``, los textos de las
    celdas que no están en la lista (sin su número); ``dudosos``, los paralelos que no están
    en CursosYProfes, con los ``numeros`` del original (las dos últimas cifras) y los ids
    completos en ``paralelos``. ``sin_paralelo`` es ``demanda_sin_paralelo``.

    Se entregan los datos y no el texto, que cita celdas pintadas que ya no existen (equipo,
    2026-12-15). Todo en unidades UTF-16, como ``sort()``.

    Origen: PF_Todo.gs › pfTextoFiltroAsignaturas_
    """
    semestre = config.get("asignaturasSemestre")
    if not verdadero(semestre) or not len(semestre):  # type: ignore[arg-type]
        return None
    fuera: set[str] = set()
    numeros: dict[str, set[str]] = {}
    paralelos: dict[str, set[str]] = {}
    for e in catalogo.get("excluidas") or []:
        if e["motivo"] == "paralelo":
            n = cortar_js(e["paralelo"], -2)
            numeros.setdefault(e["curso"], set()).add(n[1:] if n.startswith("0") else n)
            paralelos.setdefault(e["curso"], set()).add(e["paralelo"])
        else:
            fuera.add(_NUMERO_FINAL.sub("", e["texto"], count=1))
    return {
        "hoja": config.get("hojaAsignaturasUsada"),
        "asignaturas": len(catalogo["asignaturas"]),
        "fuera": sorted(fuera, key=orden_utf16_js),
        "dudosos": [{"curso": k, "numeros": sorted(numeros[k], key=orden_utf16_js),
                     "paralelos": sorted(paralelos[k], key=orden_utf16_js)}
                    for k in sorted(numeros, key=orden_utf16_js)],
        "sinParalelo": list(sin_paralelo),
    }


__all__ = ["datos_filtro_asignaturas", "demanda_sin_paralelo", "nota_excluida"]
