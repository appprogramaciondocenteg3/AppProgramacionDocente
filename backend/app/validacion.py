"""El mensaje en español de un pedido mal formado (Sesión 13h, specs/pedidos-pantallas).

Solo da texto: nunca repite el valor recibido (un ``NaN`` no cabe en JSON y un texto puede ser enorme).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.escenarios.modelo import utf8

_UBICACIONES = {"body", "query", "path", "header", "cookie"}
_TIPOS = {
    "int_type": "un número entero", "int_parsing": "un número entero", "int_from_float": "un número entero",
    "float_type": "un número", "float_parsing": "un número", "finite_number": "un número finito",
    "string_type": "un texto", "bool_type": "verdadero o falso", "bool_parsing": "verdadero o falso",
    "list_type": "una lista", "dict_type": "un objeto", "model_type": "un objeto", "model_attributes_type": "un objeto",
}


def _campo(loc: Sequence[Any]) -> str:
    """El nombre del campo: el último nombre de ``loc`` que no es la ubicación ni la etiqueta del cambio;
    con su posición si es de una lista («profesores[2]»)."""
    partes = [x for x in loc if not (isinstance(x, str) and x in _UBICACIONES)]
    nombre, posicion = "", None
    for x in partes:
        if isinstance(x, int):
            posicion = x
        else:
            nombre, posicion = str(x), None
    nombre = utf8(nombre) or "el pedido"
    return nombre if posicion is None else f"{nombre}[{posicion}]"


def _numero(x: object) -> str:
    if isinstance(x, float):
        return str(int(x)) if x.is_integer() else str(x).replace(".", ",")
    return str(x)


def _frase(e: Mapping[str, Any]) -> str:
    tipo, ctx = e["type"], e.get("ctx") or {}
    campo = _campo(e.get("loc") or ())
    if tipo == "missing":
        return f"Falta {campo}."
    if tipo == "extra_forbidden":
        return f"{campo} no se acepta en este pedido."
    if tipo in _TIPOS:
        return f"{campo} tiene que ser {_TIPOS[tipo]}."
    if tipo in ("greater_than", "greater_than_equal", "less_than", "less_than_equal"):
        cota = {"greater_than": ("mayor que", "gt"), "greater_than_equal": ("al menos", "ge"),
                "less_than": ("menor que", "lt"), "less_than_equal": ("como máximo", "le")}[tipo]
        return f"{campo} tiene que ser {cota[0]} {_numero(ctx.get(cota[1]))}."
    if tipo == "too_long":
        return f"{campo} admite como máximo {ctx.get('max_length')} elementos."
    if tipo == "too_short":
        return f"{campo} necesita al menos {ctx.get('min_length')} elementos."
    if tipo == "literal_error":
        return f"{campo} no es un valor válido: se espera {utf8(str(ctx.get('expected', '')))}."
    if tipo in ("union_tag_invalid", "union_tag_not_found"):
        return f"{campo}: tipo de cambio desconocido."
    if tipo == "json_invalid":
        return "El cuerpo del pedido no es un JSON válido."
    if tipo == "value_error":
        texto = utf8(str(ctx.get("error", ""))) or utf8(e.get("msg", ""))
        return texto if texto.endswith(".") else texto + "."
    return f"{campo} no es válido."


def mensaje_de_validacion(errores: Sequence[Mapping[str, Any]]) -> str:
    """«Pedido mal formado: …» con el primer error y, si hay más, cuántos."""
    if not errores:
        return "Pedido mal formado."
    resto = len(errores) - 1
    extra = "" if not resto else (" Hay 1 error más." if resto == 1 else f" Hay {resto} errores más.")
    return "Pedido mal formado: " + _frase(errores[0]) + extra
