"""Editar el escenario: aplicar un cambio, deshacer y regenerar (Sesión 13c, R-GUA-01).

Traduce cada pedido a las ediciones de ``motor.cambios`` y guarda el resultado con su pendiente
y su entrada de deshacer. Aquí solo se comprueba que la edición se pueda pedir: las reglas son del
motor. specs/escenario-edicion/SPEC.md.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from typing import Any

from app.escenarios.almacen import Almacen
from app.escenarios.consultas import admitido, clase_en, contexto_vigente, exigir_paralelo
from app.escenarios.modelo import ErrorEscenario, Escenario, utf8
from app.escenarios.profesores import tabla_antes, volver_tabla
from app.escenarios.servicio import ahora, con_entrada, foto_antes, fotografiar, guardar_cambio, regenerar, volver_a
from app.escenarios.vistas import nombres_visibles
from motor import cambios as motor
from motor.cambios.profesores import CLAVE_TABLA
from motor.catalogo import texto
from motor.constantes import etiqueta_bloque
from motor.diagnosticos import clases_movibles_de_sala, fuera_de_planilla, info_salas
from motor.diagnosticos.fuera import grupos_de_bloqueos
from motor.prediccion import matriz_prediccion
from motor.vigencia import huella_paralelos


def _no(codigo: str, mensaje: str) -> ErrorEscenario:
    return ErrorEscenario(422, codigo, utf8(mensaje))


def _trabajo(e: Escenario) -> dict[str, Any]:
    if e.trabajo is None:
        raise ErrorEscenario(409, "sin_fotografia", "Todavía no hay fotografía del semestre: genera la predicción.")
    return e.trabajo


def _prediccion(e: Escenario) -> list[Any]:
    """Para lo que reparte alumnos: exige la fotografía al día, porque ``verificado`` compara con ella."""
    contexto_vigente(e)
    assert e.prediccion is not None
    return matriz_prediccion(e.prediccion["asignaciones"])


# --- Un cambio de cada tipo: del pedido al trabajo nuevo ---


def _mover(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    clase = clase_en(e, c["paralelo"], c["bloqueDesde"], c["columna"])
    if c["destino"] == c["bloqueDesde"]:
        raise _no("movimiento_invalido", f"{c['paralelo']} ya está en {etiqueta_bloque(c['destino'])}. "
                                         "Para cambiarla de sala en el mismo bloque, usa el cambio «sala».")
    prediccion = _prediccion(e)
    try:
        return motor.mover_clase(t, e.config_motor, prediccion, clase, c["paralelo"], c["bloqueDesde"], c["destino"],
                                 c["salaDestino"], nombres_sala=nombres_visibles(e), modo="v07",
                                 excepcion=c.get("excepcion"))
    except motor.MovimientoBloqueado as x:
        raise _no(x.codigo or "movimiento_invalido", str(x)) from x


def _sala(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    clase = clase_en(e, c["paralelo"], c["bloque"], c["columna"])
    sala = next((s for s in motor.salas_mismo_bloque(e.grilla, clase, e.config_motor)
                 if s["columna"] == c["salaDestino"]), None)
    if sala is None:
        raise _no("sala_no_disponible", f"Esa sala no está libre en {etiqueta_bloque(c['bloque'])}.")
    return motor.cambiar_sala(t, e.config_motor, clase, c["paralelo"], sala, nombres_visibles(e))


def _agregar(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    v = motor.validar_agregar(e.grilla, e.config_motor, {
        "paralelo": utf8(c["paralelo"]), "actividad": c["actividad"], "destino": c["destino"],
        "columnaDestino": c["salaDestino"]})
    if "error" in v:
        raise _no(v["codigo"], v["error"])
    return motor.agregar_clase(t, e.config_motor, _prediccion(e), v["texto"], v["actividad"], c["destino"],
                               c["salaDestino"], v["existente"], nombres_sala=nombres_visibles(e))


def _actividad(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    clase = clase_en(e, c["paralelo"], c["bloque"], c["columna"])
    return motor.cambiar_tipo(t, e.config_motor, clase, c["paralelo"], c["actividad"])


def _a3(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    return motor.alternar_a3(t, clase_en(e, c["paralelo"], c["bloque"], c["columna"]), c["paralelo"],
                             nombres_visibles(e))


def _eliminar(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    clase = clase_en(e, c["paralelo"], c["bloque"], c["columna"])
    return motor.eliminar_clase(t, e.config_motor, _prediccion(e), clase, c["paralelo"])


def _intercambio(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    """Solo entre las clases que usa el diagnóstico de distribución: en otras, la réplica o la marca A3
    quedarían con la clase equivocada."""
    a, b = (clase_en(e, x["paralelo"], c["bloque"], x["columna"]) for x in (c["a"], c["b"]))
    movibles = {x["columna"] for x in clases_movibles_de_sala(
        a["fila"], e.grilla, e.catalogo, e.recursos, e.config_motor, info_salas(e.datos["horarios"], e.catalogo))}
    if a["columna"] == b["columna"] or not {a["columna"], b["columna"]} <= movibles:
        raise _no("no_intercambiable", "Esas dos clases no pueden intercambiar sus salas: tienen que ser dos clases "
                                       "propias, sin réplica ni A3, en salas de capacidad conocida.")
    return motor.intercambiar_salas(t, {"id": c["bloque"], "a": {"e": a, "de": a["columna"]},
                                        "b": {"e": b, "de": b["columna"]}}, nombres_visibles(e))


def _puede_invertir(e: Escenario, paralelo: str) -> bool:
    """La condición del botón de la app antigua y, además, que invertir haga algo: si cada clase dice un
    solo profesor, ``invertir_profesores`` no cambia nada [PROP, Sesión 13c]."""
    vacio = {"grilla": e.grilla, "estado": None, "pendientes": [], "pila": []}
    return motor.se_puede_invertir(e.recursos, paralelo) and bool(
        motor.invertir_profesores(vacio, e.config_motor, paralelo)["pila"])


def _profesores(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    exigir_paralelo(e, c["paralelo"])
    if not _puede_invertir(e, c["paralelo"]):
        raise _no("no_se_puede_invertir", f"{c['paralelo']} no tiene cátedra y taller con profesores distintos, "
                                          "escritos los dos en cada clase («CÁTEDRA, TALLER»).")
    return motor.invertir_profesores(t, e.config_motor, c["paralelo"])


def _eliminar_varios(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    """Los grupos se calculan con la grilla de ahora (revisión 11b, H3); los dos nunca comparten un texto."""
    fuera, reservas = fuera_de_planilla(e.catalogo, e.grilla, "v21"), grupos_de_bloqueos(e.grilla)
    for pedidos, grupos in ((c["fuera"], fuera), (c["reservas"], reservas)):
        falta = next((x for x in pedidos if x not in grupos), None)
        if falta is not None:
            raise _no("grupo_desconocido", f"«{falta}» no está entre lo que se puede eliminar del horario.")
    marcados = [*c["fuera"], *c["reservas"]]
    if not marcados:
        raise _no("grupo_desconocido", "Elige al menos un curso o una reserva.")
    return motor.eliminar_varios(t, {**fuera, **reservas}, marcados)


def _disponibilidad(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    sigla = texto(c["sigla"]).upper()
    if sigla not in e.recursos["nombrePorSigla"]:
        raise _no("sigla_desconocida", f"«{sigla}» no es la sigla de ningún profesor del horario.")
    try:
        return motor.agregar_disponibilidad(t, sigla, c["bloque"])
    except ValueError as x:
        raise _no("sin_disponibilidad", str(x)) from x


def _profesor(e: Escenario, t: dict[str, Any], c: Mapping[str, Any]) -> motor.Trabajo:
    """Corrige el profesor de una actividad (V-10, Sesión 13f). El bloqueo por dos clases a la vez es
    del motor (V-07)."""
    exigir_paralelo(e, c["paralelo"])
    try:
        return motor.corregir_profesor(t, e.config_motor, c["paralelo"], c["actividad"], c["profesores"])
    except motor.ProfesorBloqueado as x:
        raise ErrorEscenario(422, x.codigo, utf8(str(x)), profesor=x.profesor, bloque=x.bloque,
                             paralelos=x.paralelos) from x
    except ValueError as x:
        raise _no("profesor_invalido", str(x)) from x


_POR_TIPO: dict[str, Callable[[Escenario, dict[str, Any], Mapping[str, Any]], motor.Trabajo]] = {
    "mover": _mover, "sala": _sala, "agregar": _agregar, "actividad": _actividad, "a3": _a3, "eliminar": _eliminar,
    "intercambio": _intercambio, "profesores": _profesores, "eliminarVarios": _eliminar_varios,
    "disponibilidad": _disponibilidad, "profesor": _profesor,
}


# --- Aplicar, deshacer y regenerar ---


def _pendientes(cambios: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Los Cambios como se guardan: con su fecha y sin ``codificada`` (la fotografía, que ya está en el
    escenario y tiene los paralelos de cada alumno simulado)."""
    fecha = ahora()
    return [{**{k: v for k, v in c.items() if k != "codificada"}, "fecha": fecha} for c in cambios]


@admitido
def _editar(e: Escenario, cambio: Mapping[str, Any]) -> Escenario:
    """``e`` con el cambio aplicado, sin guardar; el mismo ``e`` si no cambia nada."""
    t = _trabajo(e)
    nuevo = _POR_TIPO[cambio["tipo"]](e, t, cambio)
    if len(nuevo["pila"]) == len(t["pila"]):
        return e
    assert e.fotografia is not None
    u = nuevo["pila"][-1]
    entrada = {k: u[k] for k in ("nPendientes", "celdas") if k in u}
    if "fotografia" in u:
        entrada["fotoAntes"] = foto_antes(e.fotografia, nuevo["fotografia"])
    tabla: dict[str, Any] = {}
    if CLAVE_TABLA in u:  # una corrección de profesor: la pila guarda solo lo que cambió de la tabla
        entrada["tablaAntes"] = tabla_antes(t.get(CLAVE_TABLA), nuevo.get(CLAVE_TABLA))
        tabla[CLAVE_TABLA] = nuevo.get(CLAVE_TABLA)
    editado = replace(e, edicion={**con_entrada(e, entrada, nuevo["grilla"],
                                                _pendientes(nuevo["pendientes"][len(t["pendientes"]):])), **tabla})
    if "fotografia" not in u:
        return editado
    # Se repartió a todos: la fotografía es la de esta grilla, también si cambió qué paralelos hay.
    return replace(editado, fotografia={
        "alumnos": nuevo["fotografia"], "bloquesFoto": nuevo["bloquesFoto"], "busquedaLocal": nuevo["busquedaLocal"],
        "origen": {**e.fotografia["origen"], "paralelos": huella_paralelos(editado.catalogo)}, "generada": ahora()})


def aplicar(almacen: Almacen, id_escenario: str, version: int, cambio: Mapping[str, Any]) -> Escenario:
    """Aplica un cambio y lo guarda con su entrada de deshacer. Si no cambia nada (una disponibilidad
    que ya estaba), no sube la versión."""
    with almacen.cambio(id_escenario, version) as actual:
        nuevo = _editar(actual, cambio)
        return actual if nuevo is actual else guardar_cambio(almacen, nuevo)


def deshacer(almacen: Almacen, id_escenario: str, version: int) -> Escenario:
    """Deshace el último cambio o la última regeneración.

    Origen: PF_App.html › deshacerUltimo (``motor.cambios.deshacer``, con la fotografía rearmada)
    """
    with almacen.cambio(id_escenario, version) as actual:
        pila = actual.edicion["pila"] if actual.edicion else []
        if not pila:
            raise ErrorEscenario(409, "nada_que_deshacer", "No hay cambios que deshacer.")
        t, guardada = _trabajo(actual), pila[-1]
        assert actual.fotografia is not None and actual.prediccion is not None
        foto = actual.fotografia
        entrada = {k: v for k, v in guardada.items() if k not in ("fotoAntes", "repartir", "tablaAntes")}
        if "fotoAntes" in guardada:
            foto = volver_a(guardada["fotoAntes"], foto["alumnos"])
            entrada |= {"fotografia": foto["alumnos"], "bloquesFoto": foto["bloquesFoto"],
                        "busquedaLocal": foto["busquedaLocal"]}
        if "tablaAntes" in guardada:
            entrada[CLAVE_TABLA] = volver_tabla(guardada["tablaAntes"], actual.tabla_profesores)
        nuevo = motor.deshacer({**t, "pila": [*pila[:-1], entrada]})
        configuracion = actual.configuracion
        if guardada.get("regeneracion"):  # la configuración sigue a la fotografía
            configuracion = {**configuracion, "usarBusquedaLocal": nuevo["busquedaLocal"]}
        assert actual.edicion is not None
        edicion = {**actual.edicion, "horarios": nuevo["grilla"], "pendientes": nuevo["pendientes"], "pila": nuevo["pila"]}
        if "tablaAntes" in guardada:
            edicion[CLAVE_TABLA] = nuevo.get(CLAVE_TABLA)
        vuelto = replace(actual, configuracion=configuracion, fotografia=foto, edicion=edicion)
        if guardada.get("repartir"):  # hubo otra predicción: servicio._sin_fotografias
            vuelto = replace(vuelto, fotografia=fotografiar(vuelto, actual.prediccion))
        return guardar_cambio(almacen, vuelto)


def regenerar_fotografia(almacen: Almacen, id_escenario: str, version: int,
                         usar_busqueda_local: bool | None) -> Escenario:
    """Genera la fotografía de nuevo, con la mejora local pedida o la que ya tiene.

    Origen: PF_Todo.gs › pfRegenerarFotografia (las réplicas son las de la predicción)
    """
    with almacen.cambio(id_escenario, version) as actual:
        _trabajo(actual)
        usar = actual.configuracion["usarBusquedaLocal"] if usar_busqueda_local is None else usar_busqueda_local
        return guardar_cambio(almacen, regenerar(actual, usar))


@admitido
def opciones(e: Escenario, paralelo: str, bloque: int, columna: int) -> dict[str, Any]:
    """Lo que se le puede ofrecer a una clase: sus salas en el mismo bloque y si se pueden invertir
    sus profesores."""
    clase = clase_en(e, paralelo, bloque, columna)
    return {"salasMismoBloque": motor.salas_mismo_bloque(e.grilla, clase, e.config_motor),
            "puedeInvertir": _puede_invertir(e, paralelo)}
