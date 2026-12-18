"""Los diagnósticos de un escenario (HANDOFF §4.9, R-DIA). Solo junta las piezas de ``motor.diagnosticos``.

specs/escenario-consultas/SPEC.md. No guardan nada.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.escenarios.consultas import admitido, contexto_vigente, exigir_paralelo
from app.escenarios.modelo import ErrorEscenario, Escenario, utf8
from app.escenarios.vistas import reparto_visible
from motor import diagnosticos as motor
from motor.catalogo import datos_filtro_asignaturas, demanda_sin_paralelo, normalizacion_de, validar_columnas
from motor.metricas import modo_ventanas_de_config
from motor.prediccion import matriz_prediccion


def _malla(e: Escenario, carreras: Sequence[str]) -> list[dict[str, Any]]:
    """Los choques de malla; si las dos tienen más paralelos, cuántas combinaciones no chocan."""
    norm = normalizacion_de(e.catalogo)
    salida = []
    for x in motor.choques_de_malla_todos(e.catalogo, e.config_motor, {c: True for c in carreras}):
        comb = None
        if not x["sinAlternativa"]:
            r = motor.combinaciones(e.catalogo, [norm.curso(x["a"]), norm.curso(x["b"])],
                                    modo_ventanas=modo_ventanas_de_config(e.config_motor))
            comb = {"sinChoque": r["sinChoque"], "total": r["total"]}
        salida.append({**x, "combinaciones": comb})
    return salida


def _filtro(e: Escenario) -> dict[str, Any] | None:
    pred, sin = e.prediccion, []
    if pred is not None:
        sin = demanda_sin_paralelo(matriz_prediccion(pred["asignaciones"]), e.catalogo, e.config_motor)
    datos = datos_filtro_asignaturas(e.config_motor, e.catalogo, sin)
    if datos is None:
        return None
    # ``numeros`` son las dos últimas cifras del original: la API da los ids completos.
    dudosos = [{"curso": d["curso"], "paralelos": d["paralelos"]} for d in datos["dudosos"]]
    return {**datos, "dudosos": dudosos, "sinParalelo": None if pred is None else datos["sinParalelo"]}


def _fuera(e: Escenario, salas: Mapping[int, Mapping[str, Any]]) -> dict[str, Any]:
    grilla = e.grilla
    grupos = motor.fuera_de_planilla(e.catalogo, grilla, "v21")
    return {"grupos": [{"tipo": motor.tipo_fuera(g, e.config_motor, "v21"), **g} for g in grupos.values()],
            "reservas": motor.bloqueos_de_sala(e.catalogo, grilla, salas)}


@admitido
def generales(e: Escenario, carreras: Sequence[str]) -> dict[str, Any]:
    """Todos los que no necesitan elegir nada. Funcionan sin predicción."""
    grilla, cat, cfg, rec = e.grilla, e.catalogo, e.config_motor, e.recursos
    salas = motor.info_salas(e.datos["horarios"], cat)  # la grilla cargada, no la editada
    horas = motor.revisar_horas(cat, cfg.get("horasMallas") or {}, cfg.get("paralelosCursos") or [])
    return {
        "replicas": None if e.prediccion is None else e.prediccion["replicas"],
        "malla": _malla(e, carreras),
        "profesores": motor.conflictos_de_profesores(cat, rec, "v07"),
        "a3": [{"bloque": b, "clases": c} for b, c in motor.solicitudes_a3(grilla, cat, rec).items()],
        "salasPropias": motor.sugerencias_salas_propias(grilla, cat, rec, cfg, salas),
        "distribucion": {"sugerencias": motor.sugerencias_distribucion(grilla, cat, rec, cfg, salas),
                         "sobrecupo": motor.sobrecupo_total(grilla, cat, salas),
                         "sobrecupoPorClase": motor.clases_con_sobrecupo(grilla, cat, salas)},
        "fuera": _fuera(e, salas),
        "horas": [{**h, "texto": motor.texto_horas(h)} for h in horas],
        "paralelosSinClases": motor.paralelos_sin_clases(cfg, cat),
        "filtro": _filtro(e),
        "avisosForma": validar_columnas(grilla),
        "hayDatos": hay_datos(e),
    }


def _alguno(valores: object) -> bool:
    return isinstance(valores, Mapping) and any(bool(v) for v in valores.values())


def hay_datos(e: Escenario) -> dict[str, bool]:
    """¿Tiene el escenario los datos que lee cada control? Sin ellos, el control da 0 o una lista
    vacía, igual que si todo estuviera bien (Sesión 13e). Qué control usa cada uno: specs/consultas-interfaz."""
    cfg = e.config_motor
    return {"disponibilidad": bool(e.recursos.get("tieneDisponibilidad")),
            "horasMallas": _alguno(cfg.get("horasMallas")),
            "capacidades": motor.hay_capacidades(e.datos["horarios"], e.catalogo),
            "semestres": _alguno(cfg.get("semestresAsignaturas")),
            "carreras": _alguno(cfg.get("carrerasAsignaturas")),
            "listaSemestre": bool(cfg.get("asignaturasSemestre")),
            "paralelosCursos": bool(cfg.get("paralelosCursos"))}


@admitido
def combinaciones_de(e: Escenario, asignaturas: Sequence[str]) -> dict[str, Any]:
    """Combinaciones de un paralelo por asignatura (R-DIA-01). Una repetida cuenta una vez y una
    desconocida va a ``sinParalelos``, también una palabra de JS, que el motor no reproduce.

    No se llama ``combinaciones``, como la del motor, para que ``tests/test_ventanas_v23.py`` no la
    confunda con ella (Sesión 13g)."""
    distintas = [utf8(a) for a in dict.fromkeys(asignaturas)]
    if len(distintas) < 2:
        raise ErrorEscenario(422, "pocas_asignaturas", "Elige dos o más asignaturas distintas.")
    conocidas = [a for a in distintas if a in e.catalogo["cursoParalelos"]]
    modo = modo_ventanas_de_config(e.config_motor)  # las ventanas de ``mejores`` (V-23)
    return {"combinaciones": {**motor.combinaciones(e.catalogo, conocidas, modo_ventanas=modo),
                              "sinParalelos": [a for a in distintas if a not in conocidas],
                              "sinCarreraComun": motor.sin_carrera_comun(e.config_motor, conocidas)}}


@admitido
def malla(e: Escenario, a: str, b: str) -> dict[str, Any]:
    """Qué hace la simulación con quienes llevan las dos asignaturas de un choque de malla."""
    for p in (a, b):
        exigir_paralelo(e, p)
    x = next((x for x in motor.choques_de_malla_todos(e.catalogo, e.config_motor) if {x["a"], x["b"]} == {a, b}), None)
    if x is None:
        raise ErrorEscenario(422, "sin_choque_de_malla", f"{a} y {b} no chocan en la malla.")
    ctx = contexto_vigente(e)
    return {"choque": x, **motor.texto_choque_malla(x, ctx["fotografia"], e.catalogo, ctx["replicas"])}


@admitido
def reparto(e: Escenario, asignatura: str) -> dict[str, Any]:
    """Por qué los alumnos de la asignatura se reparten así (R-DIA-08)."""
    if asignatura not in e.catalogo["cursoParalelos"]:
        raise ErrorEscenario(422, "asignatura_desconocida", f"{utf8(asignatura)} no tiene paralelos en el horario.")
    ctx = contexto_vigente(e)
    visible, frases = reparto_visible(motor.por_que_reparto(ctx, asignatura), ctx)
    return {"replicas": ctx["replicas"], "reparto": visible, "diagnosticos": frases}
