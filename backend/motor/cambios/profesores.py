"""Cambios, profesores: corregir el profesor de una actividad (V-10, Sesión RC5).

Como las demás ediciones (``pendientes.py``, ``ediciones.py``): recibe el «trabajo» y devuelve
uno nuevo con su Cambio en ``pendientes`` y su entrada de deshacer en ``pila`` (R-GUA-01),
sin mutar lo que recibe. La corrección no toca la grilla: vive en
``trabajo["profesoresPorActividad"]``, la tabla de ``motor.profesor_actividad``, que
``contexto_de_trabajo`` pasa a ``construir_recursos``. Ver specs/profesor-actividad/SPEC.md.

Decisión del equipo del 2026-12-17 (specs/movimientos-confirmados, pregunta 5): mover una
clase sin profesor no revisa ningún profesor supuesto; por eso, al asignar o corregir el
profesor se revisa que no quede con dos clases a la vez (V-07 [CONF Ignacio 2026-12-10]):
si queda, no se aplica (``ProfesorBloqueado``).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from motor.cambios.pendientes import Trabajo, aplicar_cambio
from motor.catalogo import construir_catalogo, texto
from motor.constantes import etiqueta_bloque
from motor.formato import texto_js
from motor.movimientos.analisis import NOMBRE_ACTIVIDAD
from motor.objeto_js import clave_js, verdadero
from motor.profesor_actividad import limpiar_nombres, profesores_por_actividad
from motor.recursos import ACTIVIDADES_CON_PROFESOR, construir_recursos, otros_en

CLAVE_TABLA = "profesoresPorActividad"


class ProfesorBloqueado(ValueError):
    """Una corrección que deja a un profesor con dos clases a la vez (V-07). ``codigo``:
    ``"ocupado"``; ``profesor``, ``bloque`` y ``paralelos`` (los otros) dicen dónde."""

    def __init__(self, texto_error: str, profesor: str, bloque: int, paralelos: list[str]) -> None:
        super().__init__(texto_error)
        self.codigo = "ocupado"
        self.profesor = profesor
        self.bloque = bloque
        self.paralelos = paralelos


def _copiar_tabla(tabla: Mapping[str, Mapping[str, Mapping[str, Any]]] | None) -> dict[str, dict[str, dict[str, Any]]]:
    return {p: {a: {"profesores": list(c["profesores"]), "origen": c["origen"]} for a, c in acts.items()}
            for p, acts in (tabla or {}).items()}


def _texto_nombres(nombres: list[str]) -> str:
    return ", ".join(nombres) if nombres else "sin profesor"


def revisar_ocupado(recursos: Mapping[str, Any], catalogo: Mapping[str, Any], paralelo: str, actividad: str,
                    nombres: Iterable[str]) -> dict[str, Any] | None:
    """El primer choque de ``nombres`` en las clases de ``actividad`` del paralelo con otra
    clase de otro paralelo en el mismo bloque (como «ya hace clases ahí» de ``conflictos``),
    o ``None``. ``{profesor, bloque, paralelos, texto}``; bloques y nombres en orden."""
    nombres = list(nombres)
    for e in catalogo.get("entradas") or []:
        if clave_js(e["paralelo"]) != paralelo or e.get("actividad") != actividad or verdadero(e.get("replica")):
            continue
        for n in nombres:
            otros = otros_en(recursos["profesorEnBloque"], texto_js(e["bloque"]) + "|" + n.upper(), paralelo)
            if otros:
                return {"profesor": n, "bloque": e["bloque"], "paralelos": otros,
                        "texto": n + " ya hace clases en " + etiqueta_bloque(e["bloque"]) + " (" + ", ".join(otros)
                        + "): no puede tener dos clases a la vez."}
    return None


def corregir_profesor(trabajo: Mapping[str, Any], config: Mapping[str, Any], paralelo: str, actividad: str,
                      profesores: Iterable[object]) -> Trabajo:
    """Corrige (o asigna, o quita con una lista vacía) los profesores de una actividad del
    paralelo; queda con origen ``"editada"`` en ``trabajo["profesoresPorActividad"]``.

    - ``paralelo``: el id del catálogo; ``actividad``: CATEDRA, TALLER o LABORATORIO (las
      ayudantías no atan al profesor, R-PRO-01); ``profesores``: nombres, que se recortan y no
      se repiten (sin distinguir mayúsculas).
    - ``ValueError`` si la actividad no ata al profesor, si el paralelo no tiene clases de esa
      actividad o si un nombre trae coma (se confundiría con «A, B»).
    - ``ProfesorBloqueado`` si un profesor nuevo queda con dos clases a la vez (V-07).
    - Mismos profesores que ahora (y en el mismo orden): no cambia nada, ni el origen.

    El Cambio es ``{tipo: "profesor", paralelo, actividad, profesores, antes, origenAntes,
    texto}``; su entrada de deshacer devuelve la tabla de antes y no toca celdas.
    """
    actividad = texto(actividad).upper()
    if actividad not in ACTIVIDADES_CON_PROFESOR:
        raise ValueError(f"{actividad or 'esa actividad'} no ata al profesor: solo cátedra, taller o laboratorio.")
    crudos = [texto(n) for n in profesores]
    if any("," in n for n in crudos):
        raise ValueError("Un nombre no puede llevar coma: escribe cada profesor por separado.")
    nombres = limpiar_nombres(crudos)
    paralelo = clave_js(paralelo)
    grilla = trabajo["grilla"]
    cat = construir_catalogo(grilla, config)
    horas = config.get("horasMallas")
    tabla = trabajo.get(CLAVE_TABLA)
    if not any(clave_js(e["paralelo"]) == paralelo and e.get("actividad") == actividad
               and not verdadero(e.get("replica")) for e in cat.get("entradas") or []):
        raise ValueError(f"{paralelo} no tiene clases de {NOMBRE_ACTIVIDAD[actividad].lower()}.")
    anterior = profesores_por_actividad(cat, horas, tabla)[paralelo][actividad]
    if anterior["profesores"] == nombres:
        return dict(trabajo)
    nueva = _copiar_tabla(tabla)
    nueva.setdefault(paralelo, {})[actividad] = {"profesores": nombres, "origen": "editada"}
    choque = revisar_ocupado(construir_recursos(grilla, cat, horas, nueva), cat, paralelo, actividad, nombres)
    if choque is not None:
        raise ProfesorBloqueado(choque["texto"], choque["profesor"], choque["bloque"], choque["paralelos"])
    undo = {"nPendientes": 1, "celdas": [], "estado": trabajo["estado"], CLAVE_TABLA: tabla}
    cambio = {"tipo": "profesor", "paralelo": paralelo, "actividad": actividad, "profesores": nombres,
              "antes": anterior["profesores"], "origenAntes": anterior["origen"],
              "texto": paralelo + ", " + NOMBRE_ACTIVIDAD[actividad].lower() + ": "
              + _texto_nombres(anterior["profesores"]) + " → " + _texto_nombres(nombres)}
    return aplicar_cambio(trabajo, [cambio], undo, **{CLAVE_TABLA: nueva})


__all__ = ["CLAVE_TABLA", "ProfesorBloqueado", "corregir_profesor", "revisar_ocupado"]
