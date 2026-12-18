"""Cambios, simulación completa: verificar un destino o una clase nueva repartiendo a todos (R-MOV-06).

Funciones de PF_App.html sin estado global (mapeo en specs/cambios/SPEC.md): ``cfg`` →
``config``; ``ctx.busquedaLocal`` → ``busqueda_local``; ``R()`` → ``replicas`` (``|| 1``);
``filasPrediccion()`` → ``prediccion`` (las filas ya decodificadas). La caché de «antes»
(``simBase``/``versionHorario``) es de la interfaz: aquí ``antes`` se pasa o se recalcula. El
tiempo (``segundos``) no lo mide el motor.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from motor.cambios.grilla import copiar_grilla, escribir_celda, fila_de_bloque, salas_libres
from motor.cambios.mover import mover_en_grilla, mover_juntas
from motor.catalogo import construir_catalogo, ocupacion_completa
from motor.catalogo.grilla import Grilla
from motor.fotografia import construir_fotografia, cursos_por_alumno
from motor.formato import texto_js
from motor.metricas import bloques_de_alumno, choques, estado_desde_fotografia, modo_ventanas_de_config
from motor.movimientos.estado import sin_prototipo
from motor.objeto_js import verdadero
from motor.resumen import armar_resumen

LIMITE_RESUMEN = 8


def replicas_o_uno(replicas: object) -> Any:
    """``(ctx && ctx.replicas) || 1``."""
    return replicas if verdadero(replicas) else 1


def config_de_simulacion(config: Mapping[str, Any], busqueda_local: object) -> dict[str, Any]:
    """``for (k in cfg) cfgSim[k] = cfg[k]; cfgSim.usarBusquedaLocal = ctx.busquedaLocal``."""
    copia = dict(config)
    copia["usarBusquedaLocal"] = busqueda_local
    return copia


def simulacion_completa(grilla: Grilla, prediccion: Sequence[Any], config: Mapping[str, Any],
                        busqueda_local: object, replicas: object) -> dict[str, Any]:
    """Todo lo que arma ``simularCompleto``: ``{config, catalogo, fotografia, estado, ocupacion,
    resumen}``. El catálogo se reconstruye desde ``grilla`` (la movida, si se verifica un destino).
    """
    cfg = config_de_simulacion(config, busqueda_local)
    cat = construir_catalogo(grilla, cfg)
    foto = construir_fotografia(cursos_por_alumno(prediccion, cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg.get("ventanaIdeal"),
                                 modo_ventanas=modo_ventanas_de_config(cfg))
    ocupacion = ocupacion_completa(cat, foto)
    resumen = armar_resumen(cat, ocupacion, est, replicas_o_uno(replicas), busqueda_local, LIMITE_RESUMEN, foto)
    return {"config": cfg, "catalogo": cat, "fotografia": foto, "estado": est, "ocupacion": ocupacion,
            "resumen": resumen}


def simular_completo(grilla: Grilla, prediccion: Sequence[Any], config: Mapping[str, Any],
                     busqueda_local: object, replicas: object) -> dict[str, Any]:
    """Reparte de nuevo a todos los alumnos de la predicción sobre ``grilla`` (mismos parámetros
    que la fotografía) y devuelve el resumen (``armar_resumen``, ya dividido por R).

    Origen: PF_App.html › simularCompleto
    """
    return simulacion_completa(grilla, prediccion, config, busqueda_local, replicas)["resumen"]


def _unir(paralelos: object) -> str:
    """``(x || []).join(",")``."""
    if not verdadero(paralelos):
        return ""
    return ",".join("" if p is None else texto_js(p) for p in paralelos)  # type: ignore[union-attr]


def repartir_de_nuevo(catalogo: Mapping[str, Any], prediccion: Sequence[Any], config: Mapping[str, Any],
                      busqueda_local: object, fotografia_actual: Sequence[Any]) -> dict[str, Any]:
    """Reparte de nuevo a **todos** los alumnos con el catálogo actual (A8, «repartir de nuevo»):
    ``{fotografia, estado, bloquesFoto, cambian}``.

    ``cambian``: alumnos simulados cuya lista (``join(",")``, ``|| []`` en los huecos) cambió,
    hasta el largo de la fotografía nueva. ``bloquesFoto`` es una copia de
    ``bloquesPorParalelo``. Quien llama ya rearmó el catálogo con la grilla nueva (como
    ``reconstruir()`` en la app antes de llamarla).

    Origen: PF_App.html › repartirDeNuevo
    """
    cfg = config_de_simulacion(config, busqueda_local)
    nueva = construir_fotografia(cursos_por_alumno(prediccion, catalogo, cfg), catalogo, cfg)["fotografia"]
    cambian = 0
    for i, lista in enumerate(nueva):
        vieja = fotografia_actual[i] if i < len(fotografia_actual) else None
        if _unir(lista) != _unir(vieja):
            cambian += 1
    bpp = catalogo["bloquesPorParalelo"]
    return {
        "fotografia": nueva,
        "estado": estado_desde_fotografia(nueva, bpp, config.get("ventanaIdeal"),
                                          modo_ventanas=modo_ventanas_de_config(config)),
        "bloquesFoto": {p: list(b) for p, b in bpp.items()},
        "cambian": cambian,
    }


def _comparar(antes: Mapping[str, Any], despues: Mapping[str, Any]) -> dict[str, Any]:
    return {"antes": antes, "despues": despues, "delta": despues["alumnosConChoque"] - antes["alumnosConChoque"],
            "deltaVentanas": despues["ventanasPorAlumno"] - antes["ventanasPorAlumno"],
            "deltaDesbalance": despues["desbalance"] - antes["desbalance"]}


def simular_destino(grilla: Grilla, entrada: Mapping[str, Any], paralelo: object, id_destino: object,
                    prediccion: Sequence[Any], config: Mapping[str, Any], busqueda_local: object, replicas: object,
                    columna_sala: int | None = None, nombres_sala: Mapping[int, str] | None = None,
                    antes: Mapping[str, Any] | None = None,
                    clases: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any] | None:
    """Verificación completa de mover la clase de ``entrada`` al bloque ``id_destino`` (R-MOV-06):
    ``{antes, despues, delta, deltaVentanas, deltaDesbalance}`` o ``None`` si no hay sala libre.

    La sala no cambia los choques: ``columna_sala`` (base 1, la elegida) o, sin ella, la
    primera de ``salas_libres``. ``antes`` es la simulación de ``grilla`` si quien llama ya la
    tiene (la caché ``simBase`` de la app); si no, se calcula.

    ``clases`` (Sesión RC2, V-24): las de ``validar_mover`` en el modo ``"v07"``, con su sala de
    destino; se mueven todas y no se usan ``entrada`` ni ``columna_sala``. Sin ellas, el modo antiguo.

    Origen: PF_App.html › simularDestino
    """
    if antes is None:
        antes = simular_completo(grilla, prediccion, config, busqueda_local, replicas)
    copia = copiar_grilla(grilla)
    fd = fila_de_bloque(copia, id_destino)
    if clases is not None:
        movida, _, _ = mover_juntas(copia, clases, fd, paralelo, config, nombres_sala)
        return _comparar(antes, simular_completo(movida, prediccion, config, busqueda_local, replicas))
    col = columna_sala - 1 if verdadero(columna_sala) else -1  # type: ignore[operator]
    if col < 0:
        libres = salas_libres(copia, fd, -1, None, config)
        if not libres:
            return None
        col = libres[0]["columna"] - 1
    movida, _, _ = mover_en_grilla(copia, entrada, fd, col, paralelo, config, nombres_sala)
    return _comparar(antes, simular_completo(movida, prediccion, config, busqueda_local, replicas))


def grilla_con_clase(grilla: Grilla, id_bloque: object, texto_paralelo: object, tipo: object,
                     config: Mapping[str, Any] | None = None, columna: int | None = None) -> list[Any] | None:
    """Copia de la grilla con la clase nueva (``texto_paralelo`` en Curso, ``tipo`` en Actividad)
    en el bloque ``id_bloque``, en la sala ``columna`` (base 1) o en la primera libre; ``None``
    si no hay sala libre.

    Origen: PF_App.html › grillaConClase
    """
    g = copiar_grilla(grilla)
    fd = fila_de_bloque(g, id_bloque)
    if columna is None:
        libres = salas_libres(g, fd, -1, None, config)
        if not libres:
            return None
        columna = libres[0]["columna"]
    escribir_celda(g, fd, columna - 1, texto_paralelo)
    escribir_celda(g, fd, columna, tipo)
    return g


def simular_agregar(grilla: Grilla, id_bloque: object, texto_paralelo: object, tipo: object,
                    prediccion: Sequence[Any], config: Mapping[str, Any], busqueda_local: object, replicas: object,
                    columna_sala: int | None = None, antes: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
    """Verificación completa de agregar una clase en ``id_bloque`` (R-ASG-03): como
    ``simular_destino``, con ``grilla_con_clase``. ``columna_sala``: la sala elegida (base 1)
    si el bloque es el elegido; si no, ``None``.

    Origen: PF_App.html › simularAgregar
    """
    if antes is None:
        antes = simular_completo(grilla, prediccion, config, busqueda_local, replicas)
    g = grilla_con_clase(grilla, id_bloque, texto_paralelo, tipo, config,
                         columna_sala if verdadero(columna_sala) else None)
    if g is None:
        return None
    return _comparar(antes, simular_completo(g, prediccion, config, busqueda_local, replicas))


def estimar_agregar(contexto: Mapping[str, Any], paralelo: str, id_bloque: object, replicas: object) -> float:
    """Cuántos inscritos del paralelo pasan a tener choque si se le agrega una clase en
    ``id_bloque`` (los demás no cambian), en alumnos por semestre (÷ R) (R-ASG-03).

    ``contexto``: el de ``pendientes.contexto_de_trabajo`` (catálogo, fotografía e índice).

    Origen: PF_App.html › estimarAgregar
    """
    bpp = contexto["catalogo"]["bloquesPorParalelo"]
    indice = contexto["indice"]
    sin_prototipo(indice, paralelo, "paralelo")
    delta = 0
    for a in indice.get(paralelo) or []:
        bl = bloques_de_alumno(contexto["fotografia"][a], bpp)
        if choques(bl + [id_bloque]) > 0 and not choques(bl) > 0:
            delta += 1
    return delta / replicas_o_uno(replicas)


__all__ = ["config_de_simulacion", "estimar_agregar", "grilla_con_clase", "repartir_de_nuevo", "replicas_o_uno",
           "simulacion_completa", "simular_agregar", "simular_completo", "simular_destino"]
