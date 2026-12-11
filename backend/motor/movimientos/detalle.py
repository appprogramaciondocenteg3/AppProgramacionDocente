"""Parte B de la Sesión 10: conflictos con su tipo y sugerencias con ``bloqueado`` y ``motivo``.

Solo lo confirmado por Ignacio el 2026-12-10 (V-07, R-MOV-11, HANDOFF §4.6):

- «{P} ya hace clases ahí (…)» (dos clases a la vez del mismo profesor) es **duro**.
- «{P} no está disponible en ese bloque» es **blando** (aviso; R-PRO-04 permite agregar la
  disponibilidad, Sesión 11).
- La clave protegida sigue abierta en V-07: se marca ``blando`` («aviso», el modo antiguo)
  y no se implementa ningún otro modo.

Es una opción aparte: ``sugerencias`` (modo antiguo, G-09/G-10) no cambia. Lo que espera a
Ignacio (destino deshabilitado al final, modos de la clave protegida) no está aquí; ver
specs/movimientos/SPEC.md.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from motor.catalogo import ids_bloques
from motor.constantes import etiqueta_bloque
from motor.formato import texto_js
from motor.movimientos.estado import id_numerico
from motor.movimientos.sugerencias import TEXTO_PROTEGIDA, sugerencias
from motor.objeto_js import clave_js, igual_estricto, leer, verdadero
from motor.recursos import _con_profesor, _de_bloque, _propia, otros_en, profesores_de_clase, sigla_de_profesor

DURO = "duro"
BLANDO = "blando"


def conflictos_detallados(recursos: Mapping[str, Any] | None, paralelo: str, bloque_desde: object,
                          bloque_hasta: object, profesor_supuesto: str | None = None,
                          protegidos: Mapping[Any, Any] | None = None) -> list[dict[str, Any]]:
    """Los conflictos de ``recursos.conflictos`` más la clave protegida, con su tipo.

    ``[{codigo, tipo, texto, profesor?, paralelos?}]`` con ``codigo`` en ``no_disponible``
    (blando), ``ocupado`` (duro: el profesor ya hace clases ahí) y ``clave_protegida``
    (blando: V-07 abierta). Los ``texto`` son, en el mismo orden, los de
    ``recursos.conflictos`` seguidos del de la clave protegida, como ``pfSugerencias_``.
    ``protegidos``: ``{id: True}`` (``ids_bloques``); sin recursos, solo la clave protegida.
    ``bloque_hasta`` debe ser un número (``TypeError`` si no).
    """
    id_numerico(bloque_hasta, "bloque_hasta")
    salida: list[dict[str, Any]] = []
    vistos: set[str] = set()
    if verdadero(recursos):
        con_taller = recursos.get("conTaller")
        con_taller = con_taller if verdadero(con_taller) else {}
        for it in _propia(recursos["entradasPorParalelo"], paralelo) or []:
            if not igual_estricto(it.get("bloque"), bloque_desde):
                continue
            actividad = it.get("actividad")
            if verdadero(it.get("replica")) or not _con_profesor(actividad):
                continue
            taller = leer(con_taller, clave_js(paralelo))
            de_clase = it["profesores"] if verdadero(it.get("profesores")) else profesores_de_clase(
                it.get("profesor"), actividad, taller)
            if not de_clase and verdadero(profesor_supuesto):
                de_clase = profesores_de_clase(profesor_supuesto, actividad, taller)
            for profesor in de_clase:
                nombre = profesor.upper()
                sigla = sigla_de_profesor(recursos, nombre)
                disp = _de_bloque(recursos["disponibilidad"], bloque_hasta) or {}
                if verdadero(recursos.get("tieneDisponibilidad")) and sigla and not verdadero(leer(disp, sigla)):
                    texto = profesor + " no está disponible en ese bloque"
                    if texto not in vistos:
                        vistos.add(texto)
                        salida.append({"codigo": "no_disponible", "tipo": BLANDO, "texto": texto,
                                       "profesor": profesor})
                ocupado = otros_en(recursos["profesorEnBloque"], texto_js(bloque_hasta) + "|" + nombre, paralelo)
                if ocupado:
                    texto = profesor + " ya hace clases ahí (" + ", ".join(ocupado) + ")"
                    if texto not in vistos:
                        vistos.add(texto)
                        salida.append({"codigo": "ocupado", "tipo": DURO, "texto": texto, "profesor": profesor,
                                       "paralelos": ocupado})
    if verdadero((protegidos or {}).get(bloque_hasta)):
        salida.append({"codigo": "clave_protegida", "tipo": BLANDO,
                       "texto": etiqueta_bloque(bloque_hasta) + TEXTO_PROTEGIDA})
    return salida


def sugerencias_detalladas(estado: Mapping[str, Any], contexto: Mapping[str, Any], paralelo: str,
                           bloque_desde: object, limite: object = None,
                           opciones: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """``sugerencias`` en el mismo orden, con tres claves más al final de cada una:
    ``conflictosDetallados``, ``bloqueado`` (algún conflicto duro) y ``motivo`` (el texto
    del primer conflicto duro, o ``None``).

    No quita ni reordena destinos: el orden antiguo ya deja al final todo lo que tiene
    conflictos. Si un destino bloqueado debe ir después de los que solo tienen avisos es
    una propuesta del equipo pendiente con Ignacio (V-07; SPEC movimientos).
    """
    op = opciones if verdadero(opciones) else {}
    config = contexto.get("config")
    protegidos = ids_bloques((config if verdadero(config) else {}).get("bloquesProtegidos"))
    salida = []
    for s in sugerencias(estado, contexto, paralelo, bloque_desde, limite, opciones):
        detalle = conflictos_detallados(contexto.get("recursos"), paralelo, bloque_desde, s["idHasta"],
                                        op.get("profesorSupuesto"), protegidos)
        if [d["texto"] for d in detalle] != s["conflictos"]:
            raise AssertionError("conflictos_detallados no coincide con conflictos")  # no debe pasar
        duros = [d for d in detalle if d["tipo"] == DURO]
        salida.append(dict(s, conflictosDetallados=detalle, bloqueado=bool(duros),
                           motivo=duros[0]["texto"] if duros else None))
    return salida
