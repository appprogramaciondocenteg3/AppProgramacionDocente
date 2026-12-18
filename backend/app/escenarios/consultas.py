"""Consultas sobre un escenario: choques por bloque, análisis, sugerencias, simulación y salas libres.

No guardan nada ni usan el candado, y no modifican los dicts del escenario.
specs/escenario-consultas/SPEC.md.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from functools import wraps
from typing import Any, ParamSpec, TypeVar

from app.escenarios.modelo import ErrorEscenario, Escenario, utf8
from app.escenarios.vistas import nombres_visibles, reparto_visible, resumen_visible
from motor.cambios import (
    fila_de_bloque, id_bloque_de_fila, replicas_o_uno, resumen_de_trabajo, salas_libres, validar_simulacion,
    verificar_destino,
)
from motor.catalogo import (
    columnas_replica, ids_bloques, normalizacion_de, nota_excluida, salas, texto, validar_columnas,
)
from motor.catalogo.grilla import celda, fila_de
from motor.constantes import etiqueta_bloque
from motor.diagnosticos import alumnos_con_clase, armar_analisis, chocan_entre, choques_de_malla, choques_por_par
from motor.formato import orden_utf16_js
from motor.movimientos import (
    alumnos_con_choque, alumnos_en_comun, con_quedarian, conflictos_detallados, resumen_tras_movimiento,
    sugerencias_detalladas, ubicar_paralelo,
)
from motor.prediccion import matriz_prediccion

_TODOS = 35  # los destinos posibles: todos los bloques
_P = ParamSpec("_P")
_R = TypeVar("_R")


def admitido(f: Callable[_P, _R]) -> Callable[_P, _R]:
    """Un dato de la planilla que el motor no reproduce (una sala llamada «constructor») es un 422."""
    @wraps(f)
    def envuelta(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        try:
            return f(*args, **kwargs)
        except NotImplementedError as e:
            raise ErrorEscenario(422, "dato_no_admitido",
                                 "La planilla tiene un nombre que no se puede analizar: " + utf8(str(e))) from e
    return envuelta


def contexto_vigente(e: Escenario) -> dict[str, Any]:
    """El contexto del motor (una copia) con ``avisosForma``. 409 si no hay fotografía o no está al día.

    Origen: PF_Todo.gs › pfContextoDesdeHorario_ (sin hojas ni caché; no la regenera)
    """
    if e.contexto is None:
        raise ErrorEscenario(409, "sin_fotografia", "Todavía no hay fotografía del semestre: genera la predicción.")
    if not e.vigencia["alDia"]:
        raise ErrorEscenario(409, "fotografia_desactualizada",
                             f"La fotografía no está al día ({e.vigencia['motivo']}). Genera la predicción de nuevo.")
    return {**e.contexto, "avisosForma": validar_columnas(e.grilla)}


def exigir_paralelo(e: Escenario, paralelo: str) -> None:
    if paralelo in e.catalogo["bloquesPorParalelo"]:
        return
    for x in e.catalogo["excluidas"]:
        if x["paralelo"] == paralelo:
            raise ErrorEscenario(422, "paralelo_excluido", nota_excluida(e.config_motor, x))
    raise ErrorEscenario(422, "paralelo_desconocido", f"{utf8(paralelo)} no está en el horario.")


def _exigir_clase(e: Escenario, paralelo: str, bloque: int) -> None:
    exigir_paralelo(e, paralelo)
    if bloque not in e.catalogo["bloquesPorParalelo"][paralelo]:
        raise ErrorEscenario(422, "sin_clase_en_bloque", f"{paralelo} no tiene clases en {etiqueta_bloque(bloque)}.")


def _supuesto(profesor: str | None) -> str | None:
    return texto(profesor).upper() or None


@admitido
def choques(e: Escenario, clases: Sequence[tuple[int, int]] | None) -> dict[str, Any]:
    """Por bloque, los alumnos con dos o más de las clases elegidas (``fila, columna``; todas sin
    ``clases``) y sus choques de malla. Una réplica no cuenta: es la misma clase."""
    ctx = e.contexto if e.vigencia["alDia"] else None
    por_celda = {(x["fila"], x["columna"]): x for x in e.catalogo["entradas"]}
    if clases is None:
        elegidas = list(por_celda.values())
    else:
        if any(c not in por_celda for c in clases):
            raise ErrorEscenario(422, "clase_desconocida", "Una de las celdas pedidas no es una clase del horario.")
        elegidas = [por_celda[c] for c in dict.fromkeys(clases)]
    por_bloque: dict[int, list[Mapping[str, Any]]] = {}
    for x in elegidas:
        if not x["replica"]:
            por_bloque.setdefault(x["bloque"], []).append(x)
    bloques = []
    for b in sorted(por_bloque):
        # Por paralelo: el orden de la selección no cambia la respuesta.
        suyas = sorted(por_bloque[b], key=lambda x: orden_utf16_js(x["paralelo"]))
        paralelos = list(dict.fromkeys(x["paralelo"] for x in suyas))
        alumnos = None if ctx is None else chocan_entre(paralelos, ctx["indice"])
        malla = choques_de_malla(suyas, e.config_motor, e.catalogo)
        if alumnos or malla:
            bloques.append({"bloque": b, "alumnosConChoque": alumnos, "malla": malla})
    return {"replicas": None if ctx is None else ctx["replicas"], "bloques": bloques}


@admitido
def sugerencias(e: Escenario, paralelo: str, desde: int, reubicar: bool, profesor: str | None) -> dict[str, Any]:
    """Todos los destinos, con los bloqueados al final (R-MOV-05, V-07). Un curso de servicio no tiene
    (pfArmarAnalisis_). Desde la Sesión 13e2, ``alumnosConChoqueAhora`` y, en cada destino,
    ``alumnosConChoqueDespues`` (alumnos simulados, ya sumados)."""
    _exigir_clase(e, paralelo, desde)
    ctx = contexto_vigente(e)
    externo = normalizacion_de(e.catalogo).externo(paralelo)
    ahora = alumnos_con_choque(ctx["estado"])
    lista = [] if externo else sugerencias_detalladas(
        ctx["estado"], ctx, paralelo, desde, _TODOS, {"reubicar": reubicar, "profesorSupuesto": _supuesto(profesor)},
        modo="v07")
    return {"replicas": ctx["replicas"], "externo": externo, "sugerencias": con_quedarian(lista, ahora),
            "alumnosConChoqueAhora": ahora}


@admitido
def analizar(e: Escenario, paralelo: str, bloque: int | None, fila: int | None, columna: int | None,
             reubicar: bool, profesor: str | None, destinos: bool = True) -> dict[str, Any]:
    """El análisis de la clase: la de la celda indicada si aún está ahí, la del bloque o la primera.
    Con ``destinos=False`` no calcula las sugerencias (``sugerencias: null``; Sesión 13e).

    Origen: PF_Todo.gs › pfAnalizarCelda_ (sin caché, celda activa ni hojas de vista)
    """
    exigir_paralelo(e, paralelo)
    grilla = e.grilla
    celda_pedida = {"fila": fila + 1, "columna": columna + 1} if fila is not None and columna is not None else {}
    pos = ubicar_paralelo(grilla, e.config_motor, {"paralelo": paralelo, "bloque": bloque, **celda_pedida})
    if pos is None or pos["columna"] - 1 not in e.catalogo["columnasDeSala"]:
        raise ErrorEscenario(422, "clase_desconocida", "Esa celda no es una clase del horario.")
    f, c = pos["fila"] - 1, pos["columna"] - 1
    actual = id_bloque_de_fila(fila_de(grilla, f))
    if not isinstance(actual, int) or actual < 0:
        raise ErrorEscenario(422, "fila_sin_bloque", "Esa fila no es un bloque del horario.")
    ctx = contexto_vigente(e)
    a = armar_analisis(ctx, paralelo, actual, {"reubicar": reubicar, "profesorSupuesto": _supuesto(profesor)},
                       destinos=destinos)
    reparto, frases = reparto_visible(a["reparto"], ctx)
    nombre = next((s["nombre"] for s in salas(grilla, e.catalogo["columnasDeSala"]) if s["columna"] == c), None)
    return {"replicas": ctx["replicas"], "analisis": {
        **a, "reparto": reparto, "diagnosticoReparto": frases.get(paralelo, a["diagnosticoReparto"]),
        "resumenFoto": resumen_visible(a["resumenFoto"], normalizacion_de(e.catalogo)),
        "origen": {"fila": f, "columna": c, "sala": nombre,
                   "actividad": texto(celda(fila_de(grilla, f), c + 1)).upper()}}}


def clase_en(e: Escenario, paralelo: str, bloque: int, columna: int | None) -> dict[str, Any]:
    """La entrada del paralelo en el bloque (y en esa columna, si se indica); nunca una réplica: si se
    eligió la celda de una, es la clase de su sala real.

    Origen: PF_App.html › elegirClase (que ante una columna equivocada elige la primera; aquí es un 422)
    """
    _exigir_clase(e, paralelo, bloque)
    suyas = [x for x in e.catalogo["entradas"] if x["paralelo"] == paralelo and x["bloque"] == bloque]
    if columna is not None:
        if any(x["columna"] == columna and x["replica"] for x in suyas):
            columna = columnas_replica(e.grilla, e.config_motor)["replica"][columna]
        suyas = [x for x in suyas if x["columna"] == columna]
    clase = next((x for x in suyas if not x["replica"]), None)
    if clase is None:
        raise ErrorEscenario(422, "sin_clase_en_bloque", f"{paralelo} no tiene clases en esa sala.")
    return clase


def _movimiento(e: Escenario, paralelo: str, desde: int, columna: int | None, destino: int,
                sala: int | None) -> tuple[dict[str, Any], int]:
    """Lo que valida ``validar_simulacion`` (modo ``"v07"``) y la sala de destino (desde 1): la pedida o la primera libre."""
    clase = clase_en(e, paralelo, desde, columna)
    grilla, cfg = e.grilla, e.config_motor
    if sala is None:
        fd = fila_de_bloque(grilla, destino)
        # Sin la fila del bloque, la sala da lo mismo: la validación dice que el bloque no está.
        libres_ahi = salas_libres(grilla, fd, -1, None, cfg) if fd >= 0 else [{"columna": clase["columna"] + 1}]
        if not libres_ahi:
            raise ErrorEscenario(422, "sin_sala_libre", f"No hay salas libres en {etiqueta_bloque(destino)}.")
        sala = libres_ahi[0]["columna"]
    v = validar_simulacion(grilla, cfg, e.recursos, {"paralelo": paralelo, "fila": clase["fila"] + 1,
                                                     "columna": clase["columna"] + 1, "destino": destino,
                                                     "columnaDestino": sala})
    if "error" in v:
        raise ErrorEscenario(422, v.get("codigo") or "movimiento_invalido", v["error"])
    return v, sala


@admitido
def simular(e: Escenario, paralelo: str, desde: int, columna: int | None, destino: int, sala: int | None,
            forma: str, reubicar: bool, profesor: str | None = None) -> dict[str, Any]:
    """Cómo quedaría el semestre (cifras ya divididas por R), en una de las dos formas de A8.

    Un destino bloqueado se puede simular: no guarda nada, y la respuesta lo dice con ``bloqueado``
    y ``motivo``. Un laboratorio en dos salas mueve las dos (V-24). specs/movimientos-confirmados.
    ``profesor`` es el supuesto de una clase sin profesor: los dos campos salen de la misma función
    que los de ``sugerencias`` (equipo, 2026-12-17).

    Origen: PF_App.html › simularDestino («repartir») y PF_Todo.gs › pfVistaPrevia («afectados»)
    """
    v, sala = _movimiento(e, paralelo, desde, columna, destino, sala)
    if _supuesto(profesor) and not v["soloSala"]:
        duros = [x for x in conflictos_detallados(e.recursos, paralelo, desde, destino, _supuesto(profesor),
                                                  ids_bloques(e.config_motor.get("bloquesProtegidos")), "v07")
                 if x["tipo"] == "duro"]
        v.update(bloqueado=bool(duros), motivo=duros[0]["texto"] if duros else None)
    ctx = contexto_vigente(e)
    assert e.trabajo is not None and e.prediccion is not None
    inicio = time.perf_counter()
    if forma == "repartir":
        # Las cifras de simular_destino(clases=…) y, además, cuántos cambian de paralelo (Sesión 13e2).
        r = verificar_destino(e.grilla, v["clases"], paralelo, destino,
                              matriz_prediccion(e.prediccion["asignaciones"]), e.config_motor, ctx["busquedaLocal"], ctx["replicas"], ctx["fotografia"],
                              nombres_visibles(e))
        antes, despues = r["antes"], r["despues"]
        reubicados, cambian = None, r["cambian"] / replicas_o_uno(ctx["replicas"])
    else:
        tras = resumen_tras_movimiento(ctx, paralelo, desde, destino, reubicar)
        antes, despues, reubicados = resumen_de_trabajo(e.trabajo, ctx), tras["resumen"], tras["reubicados"]
        cambian = None
    segundos = round(time.perf_counter() - inicio, 3)
    norm = normalizacion_de(e.catalogo)
    return {"forma": forma, "antes": resumen_visible(antes, norm), "despues": resumen_visible(despues, norm),
            "delta": despues["alumnosConChoque"] - antes["alumnosConChoque"],
            "deltaVentanas": despues["ventanasPorAlumno"] - antes["ventanasPorAlumno"],
            "deltaDesbalance": despues["desbalance"] - antes["desbalance"],
            "reubicados": reubicados, "salaDestino": sala, "segundos": segundos,
            "bloqueado": v["bloqueado"], "motivo": v["motivo"],
            "salasDestino": [{"columna": x["columna"], "salaDestino": x["columnaDestino"] + 1} for x in v["clases"]],
            # Sesión 13e2: ya divididos por R; cambianDeParalelo solo con «repartir» (reubicados sigue null ahí)
            "deltaChoques": despues["choques"] - antes["choques"], "cambianDeParalelo": cambian}


@admitido
def libres(e: Escenario, bloque: int, estudiantes: int | None, columna: int | None) -> dict[str, Any]:
    """Las salas libres del bloque (R-MOV-07); ``columna`` es la sala de origen, que va primero."""
    grilla = e.grilla
    fila = fila_de_bloque(grilla, bloque)
    if fila < 0:
        raise ErrorEscenario(422, "movimiento_invalido", "No encontré el bloque de destino en la hoja.")
    return {"bloque": bloque, "salas": salas_libres(grilla, fila, columna, estudiantes, e.config_motor)}


# --- Sesión 13e (specs/consultas-interfaz) ---


@admitido
def pares(e: Escenario) -> dict[str, Any]:
    """Todos los pares de paralelos con alumnos que los tienen en el mismo bloque, también los de dos
    cursos de servicio (``servicio``). Alumnos simulados."""
    ctx = contexto_vigente(e)
    return {"replicas": ctx["replicas"],
            "pares": choques_por_par(ctx["fotografia"], e.catalogo["bloquesPorParalelo"],
                                     normalizacion=normalizacion_de(e.catalogo))}


@admitido
def genesis_libres(e: Escenario) -> dict[str, Any]:
    """Las salas Génesis libres de cada bloque de la grilla (las de ``salas_libres``, R-MOV-07)."""
    grilla, bloques = e.grilla, []
    for b in range(_TODOS):
        fila = fila_de_bloque(grilla, b)
        if fila >= 0:
            bloques.append({"bloque": b, "salas": [s for s in salas_libres(grilla, fila, -1, None, e.config_motor)
                                                   if s["genesis"]]})
    return {"bloques": bloques}


@admitido
def con_clase(e: Escenario, asignaturas: Sequence[str]) -> dict[str, Any]:
    """De los alumnos de las asignaturas, cuántos ya tienen clase en cada bloque. Alumnos simulados.
    Una asignatura sin paralelos no suma y se devuelve en ``sinParalelos``."""
    ctx = contexto_vigente(e)
    distintas = list(dict.fromkeys(utf8(a) for a in asignaturas))
    conocidas = [a for a in distintas if a in e.catalogo["cursoParalelos"]]
    r = alumnos_con_clase(e.catalogo, ctx["indice"], ctx["fotografia"], conocidas)
    return {"replicas": ctx["replicas"], "total": r["total"],
            "porBloque": [{"bloque": b, "alumnos": n} for b, n in r["porBloque"].items()],
            "sinParalelos": [a for a in distintas if a not in conocidas]}


# --- Sesión 13e2 (specs/consultas-mover) ---


@admitido
def en_comun(e: Escenario, paralelo: str) -> dict[str, Any]:
    """Los alumnos simulados que ``paralelo`` comparte con cada otro paralelo (solo los que tienen
    alguno, en el orden del catálogo): los que chocarían si su clase cae en el bloque del otro."""
    exigir_paralelo(e, paralelo)
    ctx = contexto_vigente(e)
    comunes = alumnos_en_comun(ctx["indice"], e.catalogo["paralelos"], paralelo)
    return {"replicas": ctx["replicas"], "paralelo": paralelo,
            "comunes": [{"paralelo": q, "alumnos": n} for q, n in comunes.items()]}
