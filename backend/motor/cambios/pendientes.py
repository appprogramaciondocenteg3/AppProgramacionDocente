"""Cambios pendientes y deshacer (R-GUA-01), sin estado global.

El «trabajo» es el estado de la app que cambia con cada edición: ``{grilla, fotografia,
estado, bloquesFoto, replicas, busquedaLocal, pendientes, pila}``. Lo derivado (catálogo,
recursos, índice, ocupación) lo arma ``contexto_de_trabajo`` (``reconstruir()`` de la app),
que **vuelve a armar los recursos** sobre la grilla nueva. Todas las funciones devuelven un
trabajo nuevo y no mutan lo que reciben [PROP]. Ver specs/cambios/SPEC.md.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping, Sequence
from typing import Any

from motor.cambios.grilla import escribir_celda, escribir_en_copia, fila_de_bloque, fila_js
from motor.cambios.mover import MODOS, MovimientoBloqueado, columna_replica, mover_juntas, validar_mover
from motor.cambios.simulacion import config_de_simulacion, replicas_o_uno, repartir_de_nuevo
from motor.catalogo import columnas_replica, construir_catalogo, normalizacion_de_config, ocupacion_completa, texto
from motor.catalogo.grilla import Grilla
from motor.constantes import etiqueta_bloque
from motor.fotografia import codificar_fotografia, construir_fotografia, cursos_por_alumno
from motor.metricas import estado_desde_fotografia, modo_ventanas_de_config
from motor.metricas.numeros import _dividir, _numero
from motor.movimientos import contexto
from motor.movimientos.analisis import NOMBRE_ACTIVIDAD
from motor.movimientos.estado import sin_prototipo
from motor.objeto_js import igual_estricto, indice_js, verdadero
from motor.recursos import buscar_columna, construir_recursos, separar_iniciales
from motor.resumen import armar_resumen

Trabajo = dict[str, Any]


def trabajo_inicial(grilla: Grilla, prediccion: Sequence[Any], config: Mapping[str, Any], replicas: object,
                    busqueda_local: object) -> Trabajo:
    """El trabajo recién cargado: la fotografía generada en la app sobre ``grilla``, sin cambios
    pendientes (``generarFotografia`` + ``usarFotografia`` cuando aún no hay contexto).

    Origen: PF_App.html › generarFotografia y usarFotografia (sin la caché ni la interfaz)
    """
    cat = construir_catalogo(grilla, config)
    cfg = config_de_simulacion(config, busqueda_local)
    foto = construir_fotografia(cursos_por_alumno(prediccion, cat, cfg), cat, cfg)["fotografia"]
    bpp = cat["bloquesPorParalelo"]
    return {"grilla": [list(f) if f is not None else None for f in grilla], "fotografia": foto,
            "estado": estado_desde_fotografia(foto, bpp, config.get("ventanaIdeal"),
                                      modo_ventanas=modo_ventanas_de_config(config)),
            "bloquesFoto": {p: list(b) for p, b in bpp.items()}, "replicas": replicas,
            "busquedaLocal": busqueda_local, "pendientes": [], "pila": []}


def contexto_de_trabajo(trabajo: Mapping[str, Any], config: Mapping[str, Any]) -> dict[str, Any]:
    """Lo derivado de la grilla y la fotografía del trabajo: el contexto de ``pfContexto_``
    (catálogo, fotografía, índice, ocupación, bloques, **recursos de la grilla de ahora** y
    configuración) más ``estado``, ``bloquesFoto``, ``replicas`` y ``busquedaLocal``. Si el trabajo
    trae ``profesoresPorActividad`` (V-10, Sesión RC5), los recursos la usan; si no, el original.

    Origen: PF_App.html › reconstruir
    """
    grilla = trabajo["grilla"]
    cat = construir_catalogo(grilla, config)
    rec = construir_recursos(grilla, cat, config.get("horasMallas"), trabajo.get("profesoresPorActividad"))
    ctx = contexto(cat, trabajo["fotografia"], config, rec)
    for k in ("estado", "bloquesFoto", "replicas", "busquedaLocal"):
        ctx[k] = trabajo.get(k)
    return ctx


def resumen_de_trabajo(trabajo: Mapping[str, Any], ctx: Mapping[str, Any]) -> dict[str, Any]:
    """El resumen del trabajo (ya dividido por R).

    Origen: PF_App.html › calcularResumen
    """
    cat, foto = ctx["catalogo"], trabajo["fotografia"]
    return armar_resumen(cat, ocupacion_completa(cat, foto), trabajo["estado"], replicas_o_uno(trabajo["replicas"]),
                         trabajo["busquedaLocal"], 8, foto)


def _con_choque(trabajo: Mapping[str, Any]) -> float:
    """``resumen_de_trabajo(trabajo, ctx)["alumnosConChoque"]`` con la misma cuenta de ``armar_resumen``,
    sin armar el resto del resumen (Sesión Rendimiento: ``mover_clase`` solo usa esta cifra)."""
    estado = trabajo["estado"]
    r = replicas_o_uno(trabajo["replicas"])
    sin_choque = indice_js(estado["histChoques"], 0)
    con_choque = float(_numero(estado["conCarga"]) - _numero(sin_choque if verdadero(sin_choque) else 0))
    return _dividir(con_choque, _numero(r if verdadero(r) else 1))


def celdas_de(grilla: Grilla, tocadas: Sequence[Sequence[int]]) -> list[dict[str, Any]]:
    """``{fila, columna, valores: grilla[fila].slice(columna, columna + 5)}`` por celda tocada."""
    salida = []
    for f, c in tocadas:
        fila = fila_js(grilla, f)
        if fila is None:
            raise TypeError("Cannot read properties of undefined (reading 'slice')")
        salida.append({"fila": f, "columna": c, "valores": list(fila[c:c + 5])})
    return salida


def aplicar_cambio(trabajo: Mapping[str, Any], cambios: Sequence[Mapping[str, Any]], deshacer_entrada: Mapping[str, Any],
                   **reemplazos: Any) -> Trabajo:
    """Trabajo nuevo con ``reemplazos`` (``grilla``, ``fotografia``, ``estado``…), los
    ``cambios`` al final de ``pendientes`` y ``deshacer_entrada`` al final de ``pila``.

    Origen: PF_App.html › ``pendientes.push`` y ``pilaDeshacer.push`` (R-GUA-01)
    """
    nuevo = dict(trabajo)
    nuevo.update(reemplazos)
    nuevo["pendientes"] = list(trabajo["pendientes"]) + [dict(c) for c in cambios]
    nuevo["pila"] = list(trabajo["pila"]) + [deshacer_entrada]
    return nuevo


def _veces(n: object) -> int:
    """Vueltas de ``for (k = 0; k < n; k++)`` con un número ``n``."""
    if isinstance(n, bool) or not isinstance(n, numbers.Real) or math.isnan(n) or n <= 0:
        return 0
    return math.ceil(n)


def deshacer(trabajo: Mapping[str, Any]) -> Trabajo:
    """Deshace el último cambio: restaura las celdas en orden inverso (5 valores por sala), la
    fotografía y ``bloquesFoto`` (si la entrada los tiene), lo de una regeneración, los
    reubicados y el estado; quita ``nPendientes === 0 ? 0 : (nPendientes || 1)`` pendientes.
    Con la pila vacía devuelve una copia igual.

    [OBS] Los ``valores`` de un ``slice`` corto (fila más corta que la sala) restauran
    ``undefined`` en las 5 posiciones: la fila queda más larga, con ``None``.

    Origen: PF_App.html › deshacerUltimo
    """
    nuevo = dict(trabajo)
    pila = list(trabajo["pila"])
    if not pila:
        return nuevo
    u = pila.pop()
    nuevo["pila"] = pila
    g: list[Any] = list(trabajo["grilla"])
    copiadas: set[int] = set()
    for c in reversed(u["celdas"]):
        for o in range(5):
            escribir_en_copia(g, copiadas, c["fila"], c["columna"] + o, indice_js(c["valores"], o))
    nuevo["grilla"] = g
    if verdadero(u.get("fotografia")):
        nuevo["fotografia"] = u["fotografia"]
        if verdadero(u.get("bloquesFoto")):
            nuevo["bloquesFoto"] = u["bloquesFoto"]
    if verdadero(u.get("regeneracion")):
        nuevo["replicas"] = u.get("replicas")
        nuevo["busquedaLocal"] = u.get("busquedaLocal")
        for k in ("fotoPendiente", "fotoGuardada"):  # D.fotoPendiente = u.fotoPendiente (undefined → sin la clave)
            if k in u:
                nuevo[k] = u[k]
            else:
                nuevo.pop(k, None)
        if verdadero(u.get("resumenInicial")):
            nuevo["resumenInicial"] = u["resumenInicial"]
    reubicados = u.get("reubicados")
    if verdadero(reubicados):
        foto = list(nuevo["fotografia"])
        for r in reubicados:
            i = r["alumno"]
            if i >= len(foto):
                foto.extend([None] * (i + 1 - len(foto)))
            foto[i] = r.get("antes")
        nuevo["fotografia"] = foto
    if "profesoresPorActividad" in u:  # V-10 (Sesión RC5): la tabla de antes; None = no había
        if u["profesoresPorActividad"] is None:
            nuevo.pop("profesoresPorActividad", None)
        else:
            nuevo["profesoresPorActividad"] = u["profesoresPorActividad"]
    nuevo["estado"] = u.get("estado")
    n = u.get("nPendientes")
    quitar = 0 if igual_estricto(n, 0) else (n if verdadero(n) else 1)
    pendientes = list(trabajo["pendientes"])
    for _ in range(_veces(quitar)):
        if pendientes:
            pendientes.pop()
    nuevo["pendientes"] = pendientes
    return nuevo


def _nombre_sala(nombres_sala: Mapping[int, str] | None, columna: int, respaldo: object) -> str:
    """``(salasInfo[c] || {}).nombre || respaldo``."""
    nombre = (nombres_sala or {}).get(columna)
    return texto(nombre) if verdadero(nombre) else texto(respaldo)


def _repartir(trabajo: Mapping[str, Any], grilla: Grilla, prediccion: Sequence[Any],
              config: Mapping[str, Any]) -> dict[str, Any]:
    """``reconstruir(); repartirDeNuevo()``: el catálogo de la grilla nueva y todos repartidos."""
    cat = construir_catalogo(grilla, config)
    return repartir_de_nuevo(cat, prediccion, config, trabajo["busquedaLocal"], trabajo["fotografia"])


def mover_clase(trabajo: Mapping[str, Any], config: Mapping[str, Any], prediccion: Sequence[Any],
                entrada: Mapping[str, Any], paralelo: str, id_origen: object, id_destino: object,
                columna_sala: int | None, nombre_sala: object = "",
                nombres_sala: Mapping[int, str] | None = None, modo: str = "antiguo",
                excepcion: Mapping[str, Any] | None = None) -> Trabajo:
    """Aplica el movimiento en el trabajo y **reparte de nuevo a todos** (A8): grilla nueva
    (``mover_en_grilla``), fotografía, estado y ``bloquesFoto`` de ``repartir_de_nuevo``, el
    Cambio (sin ``tipo``, como el original) y su entrada de deshacer (las celdas de las dos
    salas y de la réplica). ``verificado`` = alumnos con choque después − antes, por semestre.
    Sin destino o sin sala, no hace nada.

    Modo ``"antiguo"`` (por defecto): no valida y mueve solo la clase de ``entrada``. Modo
    ``"v07"`` (Sesión RC2): pasa antes por ``validar_mover`` con los recursos de la grilla de
    ahora y lanza ``MovimientoBloqueado`` si no se puede; mueve juntas todas las clases del
    paralelo en el bloque (V-24), en un solo Cambio, y guarda en él la ``excepcion`` de la clave
    protegida si se usó. Para cambiar de sala en el mismo bloque: ``ediciones.aplicar_cambio_sala``.

    Origen: PF_App.html › aplicarMovimiento
    """
    if modo not in MODOS:
        raise ValueError(f"modo desconocido: {modo!r}")
    if excepcion is not None and modo != "v07":
        raise ValueError('la excepción de la clave protegida es del modo "v07"')
    if id_destino is None or not verdadero(columna_sala):
        return dict(trabajo)
    grilla = trabajo["grilla"]
    ctx = contexto_de_trabajo(trabajo, config)
    fd, cd = fila_de_bloque(grilla, id_destino), columna_sala - 1  # type: ignore[operator]
    registro: dict[str, Any] = {}
    if modo == "v07":
        v = validar_mover(grilla, config, ctx["recursos"],
                          {"paralelo": paralelo, "fila": entrada["fila"] + 1, "columna": entrada["columna"] + 1,
                           "destino": id_destino, "columnaDestino": columna_sala}, modo, excepcion)
        if "error" in v:
            raise MovimientoBloqueado(v["error"], v.get("codigo"))
        clases, id_origen = v["clases"], v["desde"]
        if "excepcion" in v:
            registro = {"excepcion": v["excepcion"]}
    else:
        rep_antes = columna_replica(grilla, columnas_replica(grilla, config), entrada["fila"], entrada["columna"],
                                    paralelo, normalizacion=normalizacion_de_config(config))
        clases = [{"fila": entrada["fila"], "columna": entrada["columna"], "columnaDestino": cd,
                   "columnaReplica": rep_antes}]
    tocadas = []
    for c in clases:
        tocadas += [[c["fila"], c["columna"]], [fd, c["columnaDestino"]]]
        if c["columnaReplica"] >= 0:
            tocadas += [[c["fila"], c["columnaReplica"]], [fd, c["columnaReplica"]]]
    undo = {"celdas": celdas_de(grilla, tocadas), "fotografia": trabajo["fotografia"],
            "bloquesFoto": trabajo["bloquesFoto"], "estado": trabajo["estado"]}
    movida, nota, formatos = mover_juntas(grilla, clases, fd, paralelo, config, nombres_sala)
    antes_con = _con_choque(trabajo)
    rep = _repartir(trabajo, movida, prediccion, config)
    nuevo = dict(trabajo, grilla=movida, fotografia=rep["fotografia"], estado=rep["estado"],
                 bloquesFoto=rep["bloquesFoto"])
    despues_con = _con_choque(nuevo)
    salas = " y ".join([_nombre_sala(nombres_sala, cd, nombre_sala)]
                       + [_nombre_sala(nombres_sala, c["columnaDestino"], "") for c in clases[1:]])
    cambio = {"paralelo": paralelo, "fila": clases[0]["fila"] + 1, "columna": clases[0]["columna"] + 1,
              "destino": id_destino,
              "columnaDestino": columna_sala, "reubicar": True,
              "texto": paralelo + ": " + etiqueta_bloque(id_origen) + " → " + etiqueta_bloque(id_destino) + " ("
              + salas + ")" + nota,
              "reubicados": rep["cambian"], "formatos": formatos, "verificado": despues_con - antes_con, **registro}
    return aplicar_cambio(trabajo, [cambio], undo, grilla=movida, fotografia=rep["fotografia"],
                          estado=rep["estado"], bloquesFoto=rep["bloquesFoto"])


def agregar_clase(trabajo: Mapping[str, Any], config: Mapping[str, Any], prediccion: Sequence[Any],
                  texto_paralelo: str, tipo: str, id_destino: object, columna_sala: int | None, existente: bool,
                  nombre_sala: object = "", nombres_sala: Mapping[int, str] | None = None,
                  verificado: object = None) -> Trabajo:
    """Agrega una clase (``texto_paralelo`` en Curso y ``tipo`` en Actividad) en la sala
    ``columna_sala`` (base 1) del bloque ``id_destino`` (R-ASG-04).

    Si el paralelo ya tenía clases (``existente``), reparte de nuevo a todos y la entrada de
    deshacer quita 1 pendiente; si es nuevo, genera la fotografía de nuevo y agrega el cambio
    ``foto`` (la entrada quita 2). ``verificado``: el ``delta`` de la verificación, o ``None``.

    Origen: PF_App.html › agregarClase (sin la interfaz ni las horas faltantes)
    """
    if id_destino is None or not verdadero(columna_sala):
        return dict(trabajo)
    sin_prototipo(NOMBRE_ACTIVIDAD, tipo, "tipo")
    grilla = trabajo["grilla"]
    fd, cd = fila_de_bloque(grilla, id_destino), columna_sala - 1  # type: ignore[operator]
    undo: dict[str, Any] = {"nPendientes": 2, "celdas": celdas_de(grilla, [[fd, cd]]),
                            "fotografia": list(trabajo["fotografia"]), "estado": trabajo["estado"],
                            "bloquesFoto": trabajo["bloquesFoto"]}
    g: list[Any] = list(grilla)
    if fila_js(g, fd) is not None:
        g[fd] = list(g[fd])
    escribir_celda(g, fd, cd, texto_paralelo)
    escribir_celda(g, fd, cd + 1, tipo)
    nombre_tipo = NOMBRE_ACTIVIDAD.get(tipo) or tipo
    cambios: list[dict[str, Any]] = [{
        "tipo": "agregar", "paralelo": texto_paralelo, "actividad": tipo, "destino": id_destino,
        "columnaDestino": columna_sala,
        "texto": texto_paralelo + ": " + nombre_tipo.lower() + " nueva en " + etiqueta_bloque(id_destino) + " ("
        + _nombre_sala(nombres_sala, cd, nombre_sala) + ")",
        "verificado": verificado}]
    rep = _repartir(trabajo, g, prediccion, config)
    if existente:
        undo["nPendientes"] = 1  # ya tenía clases: todos se reparten de nuevo con el bloque nuevo
    else:  # el paralelo nuevo necesita alumnos: fotografía nueva con los mismos parámetros
        cambios.append({"tipo": "foto", "codificada": codificar_fotografia(rep["fotografia"]),
                        "replicas": replicas_o_uno(trabajo["replicas"]), "busquedaLocal": trabajo["busquedaLocal"],
                        "texto": "Fotografía regenerada para repartir alumnos a " + texto_paralelo})
    return aplicar_cambio(trabajo, cambios, undo, grilla=g, fotografia=rep["fotografia"], estado=rep["estado"],
                          bloquesFoto=rep["bloquesFoto"])


def columna_disponibilidad(grilla: Grilla, sigla: str) -> int:
    """Columna donde agregar la sigla: la de disponibilidad («Disponibilidad» o «Disponibilidad
    Agregados») donde ya aparece en algún bloque (así no cambia su tipo PLANTA/AGREGADO,
    R-PRO-06); si no aparece, «Disponibilidad»; sin ella, «Disponibilidad Agregados»; −1 si
    no hay ninguna [PROP]."""
    encabezado = fila_js(grilla, 1) or []
    columnas = [c for c in (buscar_columna(encabezado, "Disponibilidad"),
                            buscar_columna(encabezado, "Disponibilidad Agregados")) if c >= 0]
    for c in columnas:
        for f in range(2, len(grilla)):
            if sigla in separar_iniciales(indice_js(grilla[f] or [], c)):
                return c
    return columnas[0] if columnas else -1


def agregar_disponibilidad(trabajo: Mapping[str, Any], sigla: str, id_bloque: object) -> Trabajo:
    """Al aceptar el aviso «{P} no está disponible en ese bloque», agrega la sigla a la
    disponibilidad del bloque como Cambio (R-PRO-04, V-07 [CONF Ignacio 2026-12-10]; forma [PROP]).

    Escribe la sigla al final de la celda de disponibilidad de la fila del bloque
    (``columna_disponibilidad``). El Cambio es ``{tipo: "disponibilidad", sigla, bloque, texto}``
    y su entrada de deshacer guarda las 5 celdas que terminan en esa (todas existen: no
    alarga la fila). Como lo demás, ``contexto_de_trabajo`` vuelve a leer la disponibilidad de
    la grilla. ``ValueError`` si no hay columna de disponibilidad o fila del bloque; si la
    sigla ya está en esa celda, no cambia nada.
    """
    sigla = texto(sigla).upper()
    grilla = trabajo["grilla"]
    c = columna_disponibilidad(grilla, sigla)
    fd = fila_de_bloque(grilla, id_bloque)
    if c < 0 or fd < 0 or not sigla:
        raise ValueError("No hay dónde agregar la disponibilidad: falta la columna, el bloque o la sigla.")
    actual = texto(indice_js(grilla[fd], c))
    if sigla in separar_iniciales(actual):
        return dict(trabajo)
    inicio = max(c - 4, 0)
    undo = {"nPendientes": 1, "celdas": celdas_de(grilla, [[fd, inicio]]), "estado": trabajo["estado"]}
    g: list[Any] = list(grilla)
    g[fd] = list(g[fd])
    escribir_celda(g, fd, c, actual + ", " + sigla if actual else sigla)
    cambio = {"tipo": "disponibilidad", "sigla": sigla, "bloque": id_bloque,
              "texto": sigla + " disponible en " + etiqueta_bloque(id_bloque)}
    return aplicar_cambio(trabajo, [cambio], undo, grilla=g)


__all__ = ["Trabajo", "agregar_clase", "agregar_disponibilidad", "aplicar_cambio", "celdas_de",
           "columna_disponibilidad", "contexto_de_trabajo", "deshacer", "mover_clase", "resumen_de_trabajo",
           "trabajo_inicial"]
