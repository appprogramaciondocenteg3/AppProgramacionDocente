"""Conflictos con su tipo y sugerencias con ``bloqueado`` y ``motivo`` (V-07, R-MOV-04, 05 y 11).

- «{P} ya hace clases ahí (…)» (dos clases a la vez del mismo profesor) es **duro**.
- «{P} no está disponible en ese bloque» es **blando** (aviso; R-PRO-04 permite agregar la
  disponibilidad).
- La clave protegida es **dura** en el modo ``"v07"`` [CONF Ignacio 2026-12-14] y los destinos
  bloqueados van al final (Sesión RC2, specs/movimientos-confirmados). En el modo
  ``"antiguo"``, el de por defecto, es blanda y el orden es el de ``sugerencias``.

``sugerencias`` (G-09/G-10) no cambia en ningún modo.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from motor.catalogo import ids_bloques
from motor.constantes import TOTAL_BLOQUES, etiqueta_bloque
from motor.movimientos.estado import id_numerico
from motor.movimientos.sugerencias import TEXTO_PROTEGIDA, sugerencias
from motor.objeto_js import cortar_lista_js, verdadero
from motor.recursos import conflictos_con_codigo

DURO = "duro"
BLANDO = "blando"
MODOS = ("antiguo", "v07")


def _exigir_modo(modo: str) -> None:
    if modo not in MODOS:
        raise ValueError(f"modo desconocido: {modo!r}")


def conflictos_detallados(recursos: Mapping[str, Any] | None, paralelo: str, bloque_desde: object,
                          bloque_hasta: object, profesor_supuesto: str | None = None,
                          protegidos: Mapping[Any, Any] | None = None, modo: str = "antiguo") -> list[dict[str, Any]]:
    """Los conflictos de ``recursos.conflictos`` más la clave protegida, con su tipo.

    ``[{codigo, tipo, texto, profesor?, paralelos?}]`` con ``codigo`` en ``no_disponible``
    (blando), ``ocupado`` (duro: el profesor ya hace clases ahí) y ``clave_protegida``
    (duro en el modo ``"v07"``; blando en el ``"antiguo"``). Los ``texto`` son, en el mismo orden, los de
    ``recursos.conflictos`` seguidos del de la clave protegida, como ``pfSugerencias_``.
    ``protegidos``: ``{id: True}`` (``ids_bloques``); sin recursos, solo la clave protegida.
    ``bloque_hasta`` debe ser un número (``TypeError`` si no).
    """
    _exigir_modo(modo)
    id_numerico(bloque_hasta, "bloque_hasta")
    salida: list[dict[str, Any]] = []
    if verdadero(recursos):
        for c in conflictos_con_codigo(recursos, paralelo, bloque_desde, bloque_hasta, profesor_supuesto):
            d = {"codigo": c["codigo"], "tipo": DURO if c["codigo"] == "ocupado" else BLANDO,
                 "texto": c["texto"], "profesor": c["profesor"]}
            if "paralelos" in c:
                d["paralelos"] = c["paralelos"]
            salida.append(d)
    if verdadero((protegidos or {}).get(bloque_hasta)):
        salida.append({"codigo": "clave_protegida", "tipo": DURO if modo == "v07" else BLANDO,
                       "texto": etiqueta_bloque(bloque_hasta) + TEXTO_PROTEGIDA})
    return salida


def sugerencias_detalladas(estado: Mapping[str, Any], contexto: Mapping[str, Any], paralelo: str,
                           bloque_desde: object, limite: object = None,
                           opciones: Mapping[str, Any] | None = None, modo: str = "antiguo") -> list[dict[str, Any]]:
    """``sugerencias`` con tres claves más al final de cada una:
    ``conflictosDetallados``, ``bloqueado`` (algún conflicto duro) y ``motivo`` (el texto
    del primer conflicto duro, o ``None``).

    Modo ``"antiguo"`` (por defecto): el mismo orden. Modo ``"v07"`` [CONF Ignacio
    2026-12-14]: los bloqueados van al final, también la clave protegida; dentro de cada
    grupo se conserva el orden de R-MOV-05, y ``limite`` corta la lista ya ordenada. No quita
    ningún destino por estar bloqueado.
    """
    _exigir_modo(modo)
    op = opciones if verdadero(opciones) else {}
    config = contexto.get("config")
    protegidos = ids_bloques((config if verdadero(config) else {}).get("bloquesProtegidos"))
    salida = []
    pedidas = TOTAL_BLOQUES if modo == "v07" else limite
    for s in sugerencias(estado, contexto, paralelo, bloque_desde, pedidas, opciones):
        detalle = conflictos_detallados(contexto.get("recursos"), paralelo, bloque_desde, s["idHasta"],
                                        op.get("profesorSupuesto"), protegidos, modo)
        if [d["texto"] for d in detalle] != s["conflictos"]:
            raise AssertionError("conflictos_detallados no coincide con conflictos")  # no debe pasar
        duros = [d for d in detalle if d["tipo"] == DURO]
        salida.append(dict(s, conflictosDetallados=detalle, bloqueado=bool(duros),
                           motivo=duros[0]["texto"] if duros else None))
    if modo == "v07":
        salida.sort(key=lambda s: s["bloqueado"])  # estable: conserva R-MOV-05 en cada grupo
        return cortar_lista_js(salida, limite if verdadero(limite) else 10)
    return salida
