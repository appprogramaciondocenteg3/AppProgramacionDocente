"""Cambios, mover: la clase en la grilla (R-MOV-08) y la validación de un movimiento (R-MOV-10, V-07).

``mover_en_grilla`` es ``moverEnGrilla`` de PF_App.html sin estado global ni mutación
[PROP]: devuelve una grilla nueva. ``validar_mover`` reúne las validaciones duras de
``pfMoverParalelo`` (cuya escritura en la hoja no se migra) y, en el modo ``"v07"``, lo
confirmado por Ignacio el 2026-12-10. Ver specs/cambios/SPEC.md.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from motor.catalogo import columnas_de_sala, columnas_replica, construir_catalogo, es_marca_a3, ids_bloques
from motor.catalogo import NORMALIZACION_ANTIGUA, Normalizacion, normalizacion_de_config, texto
from motor.cambios.grilla import (DESPLAZAMIENTOS_MOVIBLES, _numero_de, entero_js, escribir_en_copia, fila_de_bloque,
                                  leer_celda, validar_origen)
from motor.catalogo.grilla import Grilla
from motor.config import config_por_defecto
from motor.constantes import etiqueta_bloque
from motor.objeto_js import igual_estricto, verdadero
from motor.recursos import conflictos_con_codigo, sigla_de_profesor

TEXTO_PROTEGIDA = " es clave protegida de la Escuela"
MODOS = ("antiguo", "v07")


def columna_replica(grilla: Grilla, rep: Mapping[str, Mapping[int, int]], fila: int, columna: int,
                    paralelo: object, *, normalizacion: Normalizacion = NORMALIZACION_ANTIGUA) -> int:
    """Columna de la réplica de la clase (``rep.real[columna]``) si tiene el mismo paralelo; si no, −1.

    ``normalizacion``: la de la configuración (Sesión RC1b), la misma que dio ``paralelo``."""
    real = rep["real"]
    if columna in real:
        leido = normalizacion.paralelo_comparable(leer_celda(grilla, fila, real[columna]))
        if igual_estricto(leido, paralelo):
            return real[columna]
    return -1


def mover_en_grilla(grilla: Grilla, entrada: Mapping[str, Any], fila_destino: int, columna_destino: int,
                    paralelo: object, config: Mapping[str, Any] | None = None,
                    nombres_sala: Mapping[int, str] | None = None) -> tuple[list[Any], str, list[list[int]]]:
    """Mueve la clase de ``entrada`` (``{fila, columna}``, base 0) a la sala de
    ``(fila_destino, columna_destino)``: ``(grilla_nueva, nota, formatos)``.

    Mueve Curso, Actividad, Profesores y Est. (la Sala se queda) y deja ``""`` en el origen.
    Si la clase pide A3, la marca ``A3*`` viaja y el origen vuelve a mostrar
    ``nombres_sala[columna]`` (``salasInfo``). Su réplica la acompaña si va a su sala real y
    está libre ahí (« + su réplica»); si no, se quita (« · se quita su réplica»).
    ``formatos`` = ``[[f1, c1, f2, c2]]`` en base 1, uno por traslado. No muta ``grilla``.

    Origen: PF_App.html › moverEnGrilla
    """
    nombres = nombres_sala or {}
    rep = columnas_replica(grilla, config)
    ef, ec = entrada["fila"], entrada["columna"]
    col_replica = columna_replica(grilla, rep, ef, ec, paralelo, normalizacion=normalizacion_de_config(config))
    g: list[Any] = list(grilla)
    copiadas: set[int] = set()

    def escribir(f: int, c: int, valor: Any) -> None:
        escribir_en_copia(g, copiadas, f, c, valor)

    formatos: list[list[int]] = []

    def mover(f1: int, c1: int, f2: int, c2: int) -> None:
        a3 = es_marca_a3(leer_celda(g, f1, c1 + 3))
        for o in DESPLAZAMIENTOS_MOVIBLES:
            escribir(f2, c2 + o, leer_celda(g, f1, c1 + o))
            escribir(f1, c1 + o, "")
        # la marca de sala A3 viaja con la clase; la celda de origen vuelve a mostrar su sala
        if a3:
            escribir(f2, c2 + 3, "A3*")
            nombre = nombres.get(c1)
            escribir(f1, c1 + 3, nombre if verdadero(nombre) else "")
        formatos.append([f1 + 1, c1 + 1, f2 + 1, c2 + 1])

    mover(ef, ec, fila_destino, columna_destino)
    if col_replica < 0:
        return g, "", formatos
    if igual_estricto(rep["real"].get(columna_destino), col_replica) and \
            not texto(leer_celda(g, fila_destino, col_replica)):
        mover(ef, col_replica, fila_destino, col_replica)
        return g, " + su réplica", formatos
    for o in DESPLAZAMIENTOS_MOVIBLES:
        escribir(ef, col_replica + o, "")
    return g, " · se quita su réplica", formatos


def validar_mover(grilla: Grilla, config: Mapping[str, Any] | None, recursos: Mapping[str, Any] | None,
                  p: Mapping[str, Any], modo: str = "antiguo") -> dict[str, Any]:
    """¿Se puede mover? ``p`` = ``{paralelo, fila, columna, destino, columnaDestino}`` (fila y
    columnas de la hoja, base 1; ``destino`` es el id de bloque).

    Primero las validaciones duras de R-MOV-10, en el orden de ``pfMoverParalelo``: si una
    falla, ``{"error": texto}``. Si no, ``{fila, columna, desde, destino, filaDestino,
    columnaDestino, columnaReplica, soloSala, avisos}`` (índices base 0) con ``avisos`` =
    ``[{codigo, texto, aceptable, profesor?, sigla?}]``: los conflictos de
    ``recursos.conflictos_con_codigo`` y la clave protegida, en el orden de ``pfSugerencias_``.

    - ``modo="antiguo"`` (por defecto, R-MOV-11 antes [OBS]): todo conflicto es aviso.
    - ``modo="v07"`` [CONF Ignacio 2026-12-10]: «{P} ya hace clases ahí (…)» bloquea:
      ``{"error": texto, "codigo": "ocupado"}``. «No está disponible» sigue como aviso
      aceptable (al aceptar: ``pendientes.agregar_disponibilidad``). La clave protegida
      sigue como aviso (V-07 abierta).

    Origen: PF_Todo.gs › pfMoverParalelo (solo las validaciones; la escritura no se migra)
    """
    if modo not in MODOS:
        raise ValueError(f"modo desconocido: {modo!r}")
    norm = normalizacion_de_config(config)  # el modo de la configuración (Sesión RC1b)
    v = validar_origen(grilla, p, normalizacion=norm)
    if "error" in v:
        return v
    destino = entero_js(_numero_de(p, "destino"))
    fd = fila_de_bloque(grilla, destino)
    if fd < 0:
        return {"error": "No encontré el bloque de destino en la hoja."}
    cd = entero_js(_numero_de(p, "columnaDestino") - 1)
    if cd not in columnas_de_sala(grilla):
        return {"error": "La sala de destino no es válida."}
    rep = columnas_replica(grilla, config)
    if cd in rep["replica"]:
        return {"error": "Esa sala es una réplica de otra: elige una sala de verdad."}
    columna = v["columna"]
    # Si se eligió la celda de la réplica, se trabaja con la de la sala real.
    if columna in rep["replica"] and igual_estricto(
            norm.paralelo_comparable(leer_celda(grilla, v["fila"], rep["replica"][columna])), p["paralelo"]):
        columna = rep["replica"][columna]
    col_replica = columna_replica(grilla, rep, v["fila"], columna, p["paralelo"], normalizacion=norm)
    if texto(leer_celda(grilla, fd, cd)):
        return {"error": "Esa sala se ocupó en " + etiqueta_bloque(destino) + " mientras elegías. Elige otra."}
    catalogo = construir_catalogo(grilla, config)
    solo_sala = igual_estricto(destino, v["desde"])
    if not solo_sala and destino in (catalogo["bloquesPorParalelo"].get(p["paralelo"]) or []):
        return {"error": texto(p["paralelo"]) + " ya tiene clases en " + etiqueta_bloque(destino) + "."}

    avisos: list[dict[str, Any]] = []
    if not solo_sala:
        if verdadero(recursos):
            for c in conflictos_con_codigo(recursos, p["paralelo"], v["desde"], destino):
                if modo == "v07" and c["codigo"] == "ocupado":
                    return {"error": c["texto"], "codigo": "ocupado"}
                aviso = {"codigo": c["codigo"], "texto": c["texto"], "aceptable": True, "profesor": c["profesor"]}
                if c["codigo"] == "no_disponible":
                    aviso["sigla"] = sigla_de_profesor(recursos, c["profesor"].upper())
                avisos.append(aviso)
        cfg = config if verdadero(config) else config_por_defecto()
        if verdadero(ids_bloques(cfg.get("bloquesProtegidos")).get(destino)):
            avisos.append({"codigo": "clave_protegida", "texto": etiqueta_bloque(destino) + TEXTO_PROTEGIDA,
                           "aceptable": True})
    return {"fila": v["fila"], "columna": columna, "desde": v["desde"], "destino": destino, "filaDestino": fd,
            "columnaDestino": cd, "columnaReplica": col_replica, "soloSala": solo_sala, "avisos": avisos}


__all__ = ["MODOS", "columna_replica", "mover_en_grilla", "validar_mover"]
