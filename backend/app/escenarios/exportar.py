"""Las tablas de exportar (Sesión 13c2, A18): lo que cambió desde la importación, la estimación por
paralelo y las tablas de ``motor.exportar``, como filas para ``archivos``.

Sin reglas de negocio: llama al motor y da forma a lo que devuelve. Exportar solo lee el escenario:
no vacía los cambios aplicados ni sube la versión. specs/escenario-exportar/SPEC.md.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from app.escenarios import profesores
from app.escenarios.archivos import Celda, Tabla
from app.escenarios.consultas import admitido, contexto_vigente
from app.escenarios.modelo import ErrorEscenario, Escenario
from app.escenarios.servicio import cambio_visible
from app.importacion.libro import referencia
from motor.cambios import celdas_cambiadas, marcas_a3_cambiadas
from motor.catalogo import normalizacion_de, ocupacion_completa, texto
from motor.catalogo.grilla import celda
from motor.cambios.grilla import fila_js
from motor.constantes import etiqueta_bloque
from motor.diagnosticos import info_salas
from motor.exportar import (CAMPOS_POR_DEFECTO, grupos_para_exportar, ocupacion_de_salas, semana_como_tabla,
                            tabla_horarios, textos_resumen)
from motor.formato import orden_utf16_js
from motor.fotografia import estimaciones_por_fila

ACTIVIDADES_RESUMEN = ("CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO")  # PF_Todo.gs › pfActualizarResumenHorarios
FUENTES = ("AS", "PROF", "SALA")
CAMPOS = tuple(CAMPOS_POR_DEFECTO)
_SI_NO = {True: "Sí", False: "No"}


def _salas_info(e: Escenario) -> dict[int, dict[str, Any]]:
    """Las salas de la grilla cargada (``salasInfo`` de la app antigua)."""
    return info_salas(e.datos["horarios"], e.catalogo)


def _bloque_de_fila(grilla: Sequence[Any], fila: int) -> str:
    """La columna A de la fila ``fila`` (desde 1) de la grilla: «Lu 1 - 2»."""
    return texto(celda(fila_js(grilla, fila - 1) or [], 0))


def _nombre_sala(salas: Mapping[int, Mapping[str, Any]], columna: int) -> str:
    """El nombre de la sala cuya columna Curso es ``columna`` (desde 1)."""
    return texto(salas.get(columna - 1, {}).get("nombre"))


# --- Lo que cambió desde la importación (R-GUA-03, A18) ---


def _celdas(e: Escenario) -> list[dict[str, Any]]:
    return celdas_cambiadas(e.datos["horarios"], e.grilla, e.catalogo)


def _marcas(e: Escenario) -> list[dict[str, Any]]:
    return marcas_a3_cambiadas(e.datos["horarios"], e.grilla, e.catalogo, _salas_info(e))


def _excepciones(e: Escenario) -> list[dict[str, Any]]:
    """Los Cambios aplicados que levantaron una regla con autorización (``Cambio.excepcion``, RC2)."""
    return [c for c in (e.edicion or {}).get("pendientes", []) if isinstance(c.get("excepcion"), Mapping)]


@admitido
def conteos(e: Escenario) -> dict[str, int]:
    """Cuántas filas tendría cada tabla de lo que cambió."""
    return {"celdas": len(_celdas(e)), "marcasA3": len(_marcas(e)), "excepciones": len(_excepciones(e))}


def tabla_celdas(e: Escenario) -> Tabla:
    """Las celdas Curso y Actividad que cambiaron: lo que la app antigua escribía al guardar."""
    salas, original = _salas_info(e), e.datos["horarios"]
    filas: list[list[Celda]] = [["Celda", "Bloque", "Sala", "Curso antes", "Actividad antes", "Curso después",
                                 "Actividad después"]]
    for x in _celdas(e):
        filas.append([referencia(x["fila"] - 1, x["columna"] - 1), _bloque_de_fila(original, x["fila"]),
                      _nombre_sala(salas, x["columna"]), *x["antes"], *x["despues"]])
    return Tabla("Celdas cambiadas", filas)


def tabla_marcas(e: Escenario) -> Tabla:
    """Las marcas A3 que cambiaron. La celda es la de Sala, donde va la marca; al quitarla, «Restaurar con»
    dice qué vuelve a esa celda: la fórmula de la sala o su tipo (R-GUA-03)."""
    salas, original = _salas_info(e), e.datos["horarios"]
    filas: list[list[Celda]] = [["Celda", "Bloque", "Sala", "Curso", "Marca A3", "Restaurar con"]]
    for x in _marcas(e):
        f, c = x["fila"] - 1, x["columna"] - 1
        curso = texto(celda(fila_js(e.grilla, f) or [], c)) or texto(celda(fila_js(original, f) or [], c))
        restaurar = "" if x["marcar"] else ("la fórmula de la sala" if x["restaurar"] == "formula" else x["restaurar"])
        filas.append([referencia(f, c + 3), _bloque_de_fila(original, x["fila"]), _nombre_sala(salas, x["columna"]),
                      curso, "Poner" if x["marcar"] else "Quitar", restaurar])
    return Tabla("Marcas A3", filas)


def tabla_excepciones(e: Escenario, con_personas: bool = False) -> Tabla:
    """El registro de las excepciones autorizadas (el que pidió Ignacio): una fila por Cambio. Quién la
    autorizó, solo ``con_personas`` (V-15); si no, su rol."""
    filas: list[list[Celda]] = [["Cambio", "Fecha del cambio", "Regla", "Bloque", "Texto de la celda",
                                 "Autorizado por", "Fecha de la autorización", "Motivo"]]
    for c in _excepciones(e):
        x = cambio_visible(c, con_personas)["excepcion"]
        bloque = x.get("bloque")
        filas.append([texto(c.get("texto")), texto(c.get("fecha")), texto(x.get("regla")),
                      etiqueta_bloque(bloque) if isinstance(bloque, int) and 0 <= bloque < 35 else texto(bloque),
                      texto(x.get("texto")), texto(x.get("autorizadoPor")), texto(x.get("fecha")),
                      texto(x.get("motivo"))])
    return Tabla("Excepciones", filas)


# --- La estimación por paralelo (R-GUA-04) ---


def tabla_estimacion(e: Escenario) -> Tabla:
    """``Math.round(ocupación / R)`` de cada paralelo: primero los de CursosYProfes, en su orden, y después
    los del horario que no están ahí. Vacía si la fotografía no conoce el paralelo. 409 sin fotografía al día."""
    contexto_vigente(e)
    assert e.trabajo is not None and e.prediccion is not None
    cat = e.catalogo
    hoja = list(e.datos["listas"]["paralelos"])
    en_hoja = set(hoja)
    otros = [p for p in cat["paralelos"] if p not in en_hoja]
    ocupacion = ocupacion_completa(cat, e.trabajo["fotografia"])
    r = estimaciones_por_fila(hoja + otros, ocupacion, e.prediccion["replicas"], normalizacion=normalizacion_de(cat))
    filas: list[list[Celda]] = [["Paralelo", "Estimación", "En CursosYProfes"]]
    for i, p in enumerate(hoja + otros):
        v = r["valores"][i][0]  # ``redondear_js`` da un float: 3.0 se escribe 3
        filas.append([p, int(v) if isinstance(v, float) and v.is_integer() else v, _SI_NO[p in en_hoja]])
    return Tabla("Estimación", filas)


# --- Las tablas de motor.exportar (R-EXP, V-16) ---


def seleccion_motor(e: Escenario, pedida: Mapping[str, Any] | None) -> dict[str, Any]:
    """La selección de la API como la recibe el motor (``vista``, ``fuentesTabla`` y ``camposTabla``).

    Sin selección: todas las asignaturas del horario. Con profesores y sin ``campos.PROF``, la columna
    Profesor va marcada, como hace ``mostrarTabla`` (revisión de la Sesión 12, H6).
    """
    if pedida is None:
        return {"asignaturas": {a: True for a in e.catalogo["asignaturas"]}}
    campos = dict(pedida.get("campos") or {})
    if pedida.get("profesores") and "PROF" not in campos:
        campos["PROF"] = True
    sel: dict[str, Any] = {
        "asignaturas": {a: True for a in pedida.get("asignaturas") or []},
        "profesores": {p: True for p in pedida.get("profesores") or []},
        "salas": {("A3" if s == "A3" else str(s - 1)): True for s in pedida.get("salas") or []},
        "fuentes": dict(pedida.get("fuentes") or {}), "campos": campos}
    if pedida.get("combinacion") is not None:
        sel["combinacion"] = {"paralelos": {p: True for p in pedida["combinacion"]}}
    return sel


def tabla_horarios_exportable(e: Escenario, sel: Mapping[str, Any]) -> Tabla:
    """Tabla de paralelos y horarios (R-EXP-01): un grupo por asignatura, con una fila en blanco entre
    grupos y su encabezado en negrita, como ``pfExportarTablaApp``."""
    grupos = tabla_horarios(e.grilla, e.catalogo, e.recursos, e.config_motor, _salas_info(e), sel,
                            e.datos.get("directorio"))
    filas: list[list[Celda]] = []
    encabezados = []
    for g in grupos_para_exportar(grupos, sel):
        if filas:
            filas.append([])
        encabezados.append(len(filas))
        filas += [list(g["encabezado"]), *(list(f) for f in g["filas"])]
    return Tabla("Horarios", filas, tuple(encabezados))


def tabla_semana(e: Escenario, sel: Mapping[str, Any]) -> Tabla:
    """La semana como tabla (R-EXP-02): bloque × día, una clase por línea."""
    t = semana_como_tabla(e.grilla, e.catalogo, e.recursos, _salas_info(e), sel)
    return Tabla("Semana", [list(t["encabezado"]), *(list(f) for f in t["filas"])])


def tabla_resumen(e: Escenario) -> Tabla:
    """ResumenHorarios (R-EXP-03): por código y actividad, «Lu 5 - 6 (IBC 2-6)». Los códigos son los textos
    Curso de las clases (sin réplicas), sin repetir y en orden UTF-16 [PROP: la app no tiene esa hoja]."""
    grilla = e.grilla
    codigos = sorted({texto(celda(fila_js(grilla, x["fila"]) or [], x["columna"])).upper()
                      for x in e.catalogo["entradas"] if not x.get("replica")}, key=orden_utf16_js)
    textos = textos_resumen(grilla, codigos, ACTIVIDADES_RESUMEN, e.config_motor)
    return Tabla("ResumenHorarios", [["Código", *ACTIVIDADES_RESUMEN], *([c, *t] for c, t in zip(codigos, textos,
                                                                                                strict=True))])


def tabla_ocupacion(e: Escenario) -> Tabla:
    """Qué hay en cada sala y bloque, con las reservas (V-16, V-21; RC4)."""
    t = ocupacion_de_salas(e.grilla, e.catalogo, _salas_info(e), e.config_motor)
    return Tabla("Ocupación de salas", [list(t["encabezado"]), *(list(f) for f in t["filas"])])


def tabla_profesores(e: Escenario) -> Tabla:
    """El profesor de cada actividad (``Escenario.tabla_profesores`` sobre lo deducido, V-10), una fila por
    profesor. Paralelo, Actividad y Profesor son las columnas de la hoja ProfesoresPorActividad: se puede
    volver a importar. Una actividad sin profesor sale con Profesor vacío."""
    filas: list[list[Celda]] = [["Paralelo", "Actividad", "Profesor", "Origen"]]
    for a in profesores.actividades(e):
        for n in a["profesores"] or [""]:
            filas.append([a["paralelo"], a["actividad"], n, a["origen"]])
    return Tabla("ProfesoresPorActividad", filas)


def tabla_configuracion(e: Escenario) -> Tabla:
    """La configuración del escenario (con ``modoVentanas``: ausente es el modo antiguo, Sesión 13g) y la
    versión exportada. Los valores que no son texto van en JSON."""
    filas: list[list[Celda]] = [["Clave", "Valor"], ["version", e.version]]
    for k, v in e.configuracion.items():
        filas.append([k, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)])
    return Tabla("Configuración", filas)


# --- El catálogo de tablas ---

_SIN_SELECCION: dict[str, Callable[[Escenario], Tabla]] = {
    "celdas": tabla_celdas, "marcasA3": tabla_marcas,
    "estimacion": tabla_estimacion, "resumen": tabla_resumen, "ocupacionSalas": tabla_ocupacion,
    "profesores": tabla_profesores, "configuracion": tabla_configuracion}
_CON_SELECCION: dict[str, Callable[[Escenario, Mapping[str, Any]], Tabla]] = {
    "horarios": tabla_horarios_exportable, "semana": tabla_semana}
HOJAS = {"celdas": "Celdas cambiadas", "marcasA3": "Marcas A3", "excepciones": "Excepciones",
         "estimacion": "Estimación", "horarios": "Horarios", "semana": "Semana", "resumen": "ResumenHorarios",
         "ocupacionSalas": "Ocupación de salas", "profesores": "ProfesoresPorActividad",
         "configuracion": "Configuración"}
TABLAS = tuple(HOJAS)


@admitido
def tablas(e: Escenario, ids: Sequence[str], seleccion: Mapping[str, Any] | None,
           con_personas: bool = False) -> list[Tabla]:
    """Las tablas pedidas, en el orden pedido. ``con_personas``: dice quién autorizó cada excepción."""
    sel = seleccion_motor(e, seleccion)

    def una(t: str) -> Tabla:
        if t == "excepciones":
            return tabla_excepciones(e, con_personas)
        return _CON_SELECCION[t](e, sel) if t in _CON_SELECCION else _SIN_SELECCION[t](e)

    return [una(t) for t in ids]


@admitido
def disponibles(e: Escenario) -> list[dict[str, Any]]:
    """Cada tabla con su hoja y si se puede exportar ahora; si no, por qué (``motivo``)."""
    salida = []
    for t in TABLAS:
        motivo = None
        if t == "estimacion":
            try:
                contexto_vigente(e)
            except ErrorEscenario as x:
                motivo = x.cuerpo["mensaje"]
        salida.append({"tabla": t, "hoja": HOJAS[t], "disponible": motivo is None, "motivo": motivo})
    return salida


__all__ = ["ACTIVIDADES_RESUMEN", "CAMPOS", "FUENTES", "HOJAS", "TABLAS", "conteos", "disponibles",
           "seleccion_motor", "tablas"]
