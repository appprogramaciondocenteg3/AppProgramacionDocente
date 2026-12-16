"""Cambios, mover: la clase en la grilla (R-MOV-08) y la validación de un movimiento (R-MOV-10, V-07).

``mover_en_grilla`` es ``moverEnGrilla`` de PF_App.html sin estado global ni mutación
[PROP]: devuelve una grilla nueva. ``validar_mover`` reúne las validaciones duras de
``pfMoverParalelo`` (cuya escritura en la hoja no se migra) y, en el modo ``"v07"``, lo
confirmado por Ignacio en V-07 y V-24: qué bloquea, la excepción de la clave protegida y las
clases en varias salas del mismo bloque, que se mueven juntas. Ver specs/cambios/SPEC.md y
specs/movimientos-confirmados/SPEC.md.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import columnas_de_sala, columnas_replica, construir_catalogo, es_marca_a3, ids_bloques
from motor.catalogo import NORMALIZACION_ANTIGUA, Normalizacion, normalizacion_de_config, texto
from motor.cambios.grilla import (DESPLAZAMIENTOS_MOVIBLES, _numero_de, entero_js, escribir_en_copia,
                                  estudiantes_de_celda, fila_de_bloque, leer_celda, salas_libres, validar_origen)
from motor.catalogo.grilla import Grilla
from motor.config import config_por_defecto
from motor.constantes import etiqueta_bloque
from motor.objeto_js import igual_estricto, verdadero
from motor.recursos import conflictos_con_codigo, sigla_de_profesor

TEXTO_PROTEGIDA = " es clave protegida de la Escuela"
MODOS = ("antiguo", "v07")


class MovimientoBloqueado(ValueError):
    """Un movimiento que no se permite en el modo ``"v07"``. ``codigo``: ``ocupado``,
    ``clave_protegida``, ``sin_sala_libre`` o ``None`` (una validación de R-MOV-10)."""

    def __init__(self, texto_error: str, codigo: str | None = None) -> None:
        super().__init__(texto_error)
        self.codigo = codigo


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
                    nombres_sala: Mapping[int, str] | None = None, *,
                    replicas: Mapping[str, Mapping[int, int]] | None = None) -> tuple[list[Any], str, list[list[int]]]:
    """Mueve la clase de ``entrada`` (``{fila, columna}``, base 0) a la sala de
    ``(fila_destino, columna_destino)``: ``(grilla_nueva, nota, formatos)``.

    Mueve Curso, Actividad, Profesores y Est. (la Sala se queda) y deja ``""`` en el origen.
    Si la clase pide A3, la marca ``A3*`` viaja y el origen vuelve a mostrar
    ``nombres_sala[columna]`` (``salasInfo``). Su réplica la acompaña si va a su sala real y
    está libre ahí (« + su réplica»); si no, se quita (« · se quita su réplica»).
    ``formatos`` = ``[[f1, c1, f2, c2]]`` en base 1, uno por traslado. No muta ``grilla``.
    ``replicas``: las de ``columnas_replica`` si quien llama ya las tiene (``mover_juntas``).

    Origen: PF_App.html › moverEnGrilla
    """
    nombres = nombres_sala or {}
    rep = columnas_replica(grilla, config) if replicas is None else replicas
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


def mover_juntas(grilla: Grilla, clases: Sequence[Mapping[str, Any]], fila_destino: int, paralelo: object,
                 config: Mapping[str, Any] | None = None,
                 nombres_sala: Mapping[int, str] | None = None) -> tuple[list[Any], str, list[list[int]]]:
    """``mover_en_grilla`` para cada clase de ``clases`` (``[{fila, columna, columnaDestino}]``,
    base 0), todas a la fila ``fila_destino`` (V-24 [CONF Ignacio 2026-12-14]).

    Con una sola clase es ``mover_en_grilla``. Las réplicas se calculan una vez, con la grilla
    de antes de mover. La nota no se repite si las dos réplicas corren la misma suerte.
    """
    rep = columnas_replica(grilla, config)
    g: list[Any] = list(grilla)
    notas: list[str] = []
    formatos: list[list[int]] = []
    for c in clases:
        g, nota, traslados = mover_en_grilla(g, c, fila_destino, c["columnaDestino"], paralelo, config, nombres_sala,
                                             replicas=rep)
        notas.append(nota)
        formatos += traslados
    return g, "".join(dict.fromkeys(notas)), formatos


def _otras_clases(grilla: Grilla, config: Mapping[str, Any] | None, catalogo: Mapping[str, Any],
                  paralelo: object, elegida: Mapping[str, Any], desde: object,
                  fila_destino: int) -> list[dict[str, Any]] | None:
    """Las demás clases del paralelo en el bloque ``desde`` (sin réplicas), con su sala de
    destino: la misma si está libre; si no, la primera de R-MOV-07 [PROP]. ``None`` si faltan salas."""
    otras = [{"fila": e["fila"], "columna": e["columna"]} for e in catalogo["entradas"]
             if e["paralelo"] == paralelo and e["bloque"] == desde and not e["replica"]
             and (e["fila"], e["columna"]) != (elegida["fila"], elegida["columna"])]
    libres = {c: salas_libres(grilla, fila_destino, o["columna"], estudiantes_de_celda(grilla[o["fila"]], o["columna"]),
                              config) for c, o in enumerate(otras)}
    usadas = {elegida["columnaDestino"]}
    for solo_la_misma in (True, False):  # nadie ocupa la sala que otra de las clases puede conservar
        for c, o in enumerate(otras):
            if "columnaDestino" in o:
                continue
            sala = next((s["columna"] - 1 for s in libres[c] if s["columna"] - 1 not in usadas
                         and (s["misma"] or not solo_la_misma)), None)
            if sala is not None:
                o["columnaDestino"] = sala
                usadas.add(sala)
    return otras if all("columnaDestino" in o for o in otras) else None


def _exigir_completa(excepcion: object) -> None:
    """``ValueError`` si la excepción no dice, en texto, quién la autorizó y cuándo, o si el motivo
    no es texto: un ``False`` quedaría registrado como «false» (revisión RC2, H1)."""
    datos = excepcion if isinstance(excepcion, Mapping) else {}
    if not all(isinstance(datos.get(k), str) and texto(datos[k]) for k in ("autorizadoPor", "fecha")):
        raise ValueError("la excepción debe decir quién la autorizó y cuándo")
    if not isinstance(datos.get("motivo"), str | None):
        raise ValueError("el motivo de la excepción debe ser un texto")


def _registro(excepcion: Mapping[str, Any], bloque: object, texto_bloqueo: str) -> dict[str, Any]:
    """Lo que guarda el Cambio de una excepción confirmada [PROP]."""
    return {"regla": "clave_protegida", "bloque": bloque, "texto": texto_bloqueo,
            "autorizadoPor": texto(excepcion["autorizadoPor"]), "fecha": texto(excepcion["fecha"]),
            "motivo": texto(excepcion.get("motivo"))}


def validar_mover(grilla: Grilla, config: Mapping[str, Any] | None, recursos: Mapping[str, Any] | None,
                  p: Mapping[str, Any], modo: str = "antiguo",
                  excepcion: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """¿Se puede mover? ``p`` = ``{paralelo, fila, columna, destino, columnaDestino}`` (fila y
    columnas de la hoja, base 1; ``destino`` es el id de bloque).

    Primero las validaciones duras de R-MOV-10, en el orden de ``pfMoverParalelo``: si una
    falla, ``{"error": texto}``. Si no, ``{fila, columna, desde, destino, filaDestino,
    columnaDestino, columnaReplica, soloSala, avisos}`` (índices base 0) con ``avisos`` =
    ``[{codigo, texto, aceptable, profesor?, sigla?}]``: los conflictos de
    ``recursos.conflictos_con_codigo`` y la clave protegida, en el orden de ``pfSugerencias_``.

    - ``modo="antiguo"`` (por defecto, R-MOV-11 antes [OBS]): todo conflicto es aviso.
    - ``modo="v07"`` [CONF Ignacio 2026-12-10 y 2026-12-14]: «{P} ya hace clases ahí (…)» y la
      clave protegida bloquean: ``{"error": texto, "codigo": "ocupado" | "clave_protegida"}``.
      «No está disponible» sigue como aviso aceptable (al aceptar:
      ``pendientes.agregar_disponibilidad``). Agrega ``clases``: ``[{fila, columna,
      columnaDestino, columnaReplica}]``, la elegida y las demás del paralelo en ese bloque,
      que se mueven con ella (V-24); si no hay sala para todas, ``codigo: "sin_sala_libre"``.
    - ``excepcion`` (solo ``"v07"``): ``{autorizadoPor, fecha, motivo?}``, textos: la
      confirmación de la coordinación (incompleta o mal formada, ``ValueError``).
      Levanta la clave protegida, nunca ``ocupado``, y el resultado trae ``excepcion`` para el
      Cambio. Quién puede confirmar lo comprueba quien llama (13d).

    Origen: PF_Todo.gs › pfMoverParalelo (solo las validaciones; la escritura no se migra)
    """
    if modo not in MODOS:
        raise ValueError(f"modo desconocido: {modo!r}")
    if excepcion is not None:
        if modo != "v07":
            raise ValueError('la excepción de la clave protegida es del modo "v07"')
        _exigir_completa(excepcion)
    v = _revisar(grilla, config, recursos, p, modo)
    for b in v.pop("bloqueos", []):
        if b["codigo"] != "clave_protegida" or excepcion is None:
            return {"error": b["texto"], "codigo": b["codigo"]}
        v["excepcion"] = _registro(excepcion, v["destino"], b["texto"])
    return v


def validar_simulacion(grilla: Grilla, config: Mapping[str, Any] | None, recursos: Mapping[str, Any] | None,
                       p: Mapping[str, Any]) -> dict[str, Any]:
    """``validar_mover`` en el modo ``"v07"`` para simular sin aplicar: un destino bloqueado no
    es un error, y el resultado agrega ``bloqueado`` y ``motivo`` (el primer bloqueo, o
    ``None``) [PROP, Sesión RC2]. Las validaciones de R-MOV-10 sí son errores."""
    v = _revisar(grilla, config, recursos, p, "v07")
    if "error" not in v:
        bloqueos = v.pop("bloqueos")
        v.update(bloqueado=bool(bloqueos), motivo=bloqueos[0]["texto"] if bloqueos else None)
    return v


def _revisar(grilla: Grilla, config: Mapping[str, Any] | None, recursos: Mapping[str, Any] | None,
             p: Mapping[str, Any], modo: str) -> dict[str, Any]:
    """Lo común de ``validar_mover`` y ``validar_simulacion``: ``{error}`` o el movimiento, con
    ``bloqueos`` (``[{codigo, texto}]``) y ``clases`` en el modo ``"v07"``."""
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

    clases = [{"fila": v["fila"], "columna": columna, "columnaDestino": cd, "columnaReplica": col_replica}]
    if modo == "v07" and not solo_sala:  # un cambio de sala mueve solo la clase elegida
        otras = _otras_clases(grilla, config, catalogo, p["paralelo"], clases[0], v["desde"], fd)
        if otras is None:
            n = sum(e["paralelo"] == p["paralelo"] and e["bloque"] == v["desde"] and not e["replica"]
                    for e in catalogo["entradas"])
            return {"error": f"No hay salas libres en {etiqueta_bloque(destino)} para las {n} salas de "
                             f"{texto(p['paralelo'])}.", "codigo": "sin_sala_libre"}
        clases += [dict(o, columnaReplica=columna_replica(grilla, rep, o["fila"], o["columna"], p["paralelo"],
                                                          normalizacion=norm)) for o in otras]

    avisos: list[dict[str, Any]] = []
    bloqueos: list[dict[str, Any]] = []
    if not solo_sala:
        if verdadero(recursos):
            for c in conflictos_con_codigo(recursos, p["paralelo"], v["desde"], destino):
                if modo == "v07" and c["codigo"] == "ocupado":
                    bloqueos.append({"codigo": "ocupado", "texto": c["texto"]})
                    continue
                aviso = {"codigo": c["codigo"], "texto": c["texto"], "aceptable": True, "profesor": c["profesor"]}
                if c["codigo"] == "no_disponible":
                    aviso["sigla"] = sigla_de_profesor(recursos, c["profesor"].upper())
                avisos.append(aviso)
        cfg = config if verdadero(config) else config_por_defecto()
        if verdadero(ids_bloques(cfg.get("bloquesProtegidos")).get(destino)):
            protegida = {"codigo": "clave_protegida", "texto": etiqueta_bloque(destino) + TEXTO_PROTEGIDA}
            if modo == "v07":
                bloqueos.append(protegida)
            else:
                avisos.append(dict(protegida, aceptable=True))
    r = {"fila": v["fila"], "columna": columna, "desde": v["desde"], "destino": destino, "filaDestino": fd,
         "columnaDestino": cd, "columnaReplica": col_replica, "soloSala": solo_sala, "avisos": avisos}
    return dict(r, clases=clases, bloqueos=bloqueos) if modo == "v07" else r


__all__ = ["MODOS", "MovimientoBloqueado", "columna_replica", "mover_en_grilla", "mover_juntas", "validar_mover",
           "validar_simulacion"]
