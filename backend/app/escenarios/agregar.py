"""Consultas para agregar una clase (R-ASG-02 y R-ASG-03, Sesión 13e): los candidatos y la verificación
previa. No cambian el escenario; agregar de verdad es el cambio ``agregar`` de la 13c.
specs/consultas-interfaz/SPEC.md.
"""

from __future__ import annotations

import time
from typing import Any

from app.escenarios.consultas import admitido, contexto_vigente, exigir_paralelo
from app.escenarios.modelo import ErrorEscenario, Escenario, utf8
from app.escenarios.vistas import resumen_visible
from motor.cambios import estimar_por_bloque, fila_de_bloque, salas_libres, simular_agregar, validar_agregar
from motor.catalogo import ParaleloInvalido, normalizacion_de
from motor.constantes import etiqueta_bloque
from motor.diagnosticos import candidatos_agregar, conflictos_profesor_asig, profesores_asig
from motor.prediccion import matriz_prediccion


@admitido
def candidatos(e: Escenario) -> dict[str, Any]:
    """Los paralelos sin horario, los que tienen menos horas que MALLAS y los de prestación sin horario."""
    return candidatos_agregar(e.config_motor, e.catalogo)


@admitido
def simular(e: Escenario, paralelo: str, actividad: str, destino: int, sala: int | None) -> dict[str, Any]:
    """Cómo quedaría el semestre con la clase agregada (cifras ya divididas por R). Valida como el cambio
    ``agregar`` (``validar_agregar``); sin ``sala``, la primera libre del bloque.

    Origen: PF_App.html › simularAgregar (vía ``cambios.simular_agregar``)
    """
    grilla, cfg = e.grilla, e.config_motor
    if sala is None:
        fd = fila_de_bloque(grilla, destino)
        libres = salas_libres(grilla, fd, -1, None, cfg) if fd >= 0 else [{"columna": 1}]
        if not libres:
            raise ErrorEscenario(422, "sin_sala_libre", f"No hay salas libres en {etiqueta_bloque(destino)}.")
        sala = libres[0]["columna"]  # sin la fila, la validación dice que el bloque no está
    v = validar_agregar(grilla, cfg, {"paralelo": utf8(paralelo), "actividad": actividad, "destino": destino,
                                      "columnaDestino": sala})
    if "error" in v:
        raise ErrorEscenario(422, v["codigo"], utf8(v["error"]))
    ctx = contexto_vigente(e)
    assert e.prediccion is not None
    inicio = time.perf_counter()
    r = simular_agregar(grilla, destino, v["texto"], v["actividad"], matriz_prediccion(e.prediccion["asignaciones"]),
                        cfg, ctx["busquedaLocal"], ctx["replicas"], sala)
    assert r is not None  # con la sala elegida, siempre hay resultado
    segundos = round(time.perf_counter() - inicio, 3)
    antes, despues, norm = r["antes"], r["despues"], normalizacion_de(e.catalogo)
    return {"paralelo": v["paralelo"], "actividad": v["actividad"], "existente": v["existente"],
            "antes": resumen_visible(antes, norm), "despues": resumen_visible(despues, norm),
            "delta": despues["alumnosConChoque"] - antes["alumnosConChoque"],
            "deltaVentanas": despues["ventanasPorAlumno"] - antes["ventanasPorAlumno"],
            "deltaDesbalance": despues["desbalance"] - antes["desbalance"],
            "salaDestino": sala, "segundos": segundos,
            # Sesión 13h: como en /simular, ya dividido por R
            "deltaChoques": despues["choques"] - antes["choques"]}


# --- Sesión 13e2 (specs/consultas-mover) ---

_TODOS = 35


def _leer_paralelo(e: Escenario, escrito: str) -> str:
    """El id del paralelo ``escrito``, leído con la normalización del escenario. 422 ``paralelo_invalido``
    si está mal escrito o no se lee como un paralelo (los mensajes de ``validar_agregar``)."""
    norm = normalizacion_de(e.catalogo)
    try:
        pid = norm.paralelo(escrito)
    except ParaleloInvalido as x:
        raise ErrorEscenario(422, "paralelo_invalido", f"Paralelo mal escrito: {utf8(x.motivo)}.") from x
    if not pid or not norm.curso(pid):
        raise ErrorEscenario(422, "paralelo_invalido", f"{escrito.strip()} no se puede leer como un paralelo."
                             if escrito.strip() else "Falta el paralelo.")
    return pid


_ACTIVIDADES = ("CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO")  # las de ``rutas_consultas.Actividad``


def _profesor_de_la_clase(e: Escenario, paralelo: str, ids: list[int]) -> dict[str, Any]:
    """Para cada actividad, el profesor de la clase que se agregaría y, en cada bloque de ``ids`` donde
    tiene alguno, sus impedimentos (V-07: ``no_disponible`` es blando y ``ocupado``, duro). Sesión 13h.

    Origen: PF_App.html › profesoresAsig y conflictosProfesorAsig (vía ``motor.diagnosticos``)
    """
    cat, rec, cfg = e.catalogo, e.recursos, e.config_motor
    cursos = e.datos["listas"].get("profesoresCursos")
    salida: dict[str, Any] = {}
    for a in _ACTIVIDADES:
        conflictos = []
        for b in ids:
            c = conflictos_profesor_asig(b, paralelo, a, cat, rec, cfg, cursos, modo="v07")
            if c:
                conflictos.append({"bloque": b, "conflictos": c})
        salida[a] = {"profesores": profesores_asig(paralelo, a, cat, rec, cfg, cursos), "conflictos": conflictos}
    return salida


@admitido
def estimacion(e: Escenario, paralelo: str, estudiantes: int | None = None) -> dict[str, Any]:
    """Cuántos inscritos de ``paralelo`` pasarían a tener choque si se le agrega una clase en cada bloque
    de la grilla donde aún no tiene (R-ASG-03), ya dividido por R. ``bloques`` es ``null`` si el
    paralelo no tiene clases o no tiene inscritos: la app antigua no estima y pide simular.

    ``paralelo`` se lee como en ``simular`` (Sesión 13g): ``CCC3003-1`` es ``CCC3003-01``, y un texto
    que no se lee como paralelo es un 422, no un paralelo sin clases.

    Sesión 13h (specs/pedidos-pantallas): ``salasLibres``, las de cada bloque de la grilla donde el
    paralelo no tiene clase, como las da ``salas-libres`` con ``estudiantes``; y ``profesorDeLaClase``,
    por actividad, con los impedimentos en cada bloque de la grilla. Los dos, también sin estimación.

    Origen: PF_App.html › estimarAgregar (vía ``cambios.estimar_agregar``) y la condición de ``pintarGrilla``
    """
    paralelo = _leer_paralelo(e, utf8(paralelo))
    existente = any(x["paralelo"] == paralelo and not x["replica"] for x in e.catalogo["entradas"])
    if not existente and any(x["paralelo"] == paralelo for x in e.catalogo["excluidas"]):
        exigir_paralelo(e, paralelo)  # el 422 de un paralelo fuera de las listas, con su nota
    ctx = contexto_vigente(e)
    grilla, bloques = e.grilla, None
    en_grilla = [b for b in range(_TODOS) if fila_de_bloque(grilla, b) >= 0]
    tiene = set(e.catalogo["bloquesPorParalelo"].get(paralelo) or [])
    ids = [b for b in en_grilla if b not in tiene]
    if existente and ctx["indice"].get(paralelo):
        bloques = estimar_por_bloque(ctx, paralelo, ids, ctx["replicas"])
    libres = [{"bloque": b, "salas": salas_libres(grilla, fila_de_bloque(grilla, b), None, estudiantes, e.config_motor)}
              for b in ids]
    return {"replicas": ctx["replicas"], "paralelo": paralelo, "existente": existente, "bloques": bloques,
            "salasLibres": libres, "profesorDeLaClase": _profesor_de_la_clase(e, paralelo, en_grilla)}
