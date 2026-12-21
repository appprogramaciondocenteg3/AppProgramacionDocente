"""El mensaje en español de un pedido mal formado (Sesión 13h, specs/pedidos-pantallas).

Solo da texto: nunca repite el valor recibido (un ``NaN`` no cabe en JSON y un texto puede ser enorme).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from app.escenarios.modelo import utf8

_UBICACIONES = {"body", "query", "path", "header", "cookie"}
# Revisión 13h: un nombre de ``loc`` puede ser una clave que mandó el pedido (``extra_forbidden``); solo
# se repite si parece un nombre de campo, para no devolver un texto enorme ni uno con caracteres raros.
_NOMBRE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
_TIPOS = {
    "int_type": "un número entero", "int_parsing": "un número entero", "int_from_float": "un número entero",
    "float_type": "un número", "float_parsing": "un número", "finite_number": "un número finito",
    "string_type": "un texto", "bool_type": "verdadero o falso", "bool_parsing": "verdadero o falso",
    "list_type": "una lista", "dict_type": "un objeto", "model_type": "un objeto", "model_attributes_type": "un objeto",
}


_SUSTITUTO = re.compile("[\ud800-\udfff]")


def ruta_con_sustituto(valor: Any, ruta: str = "") -> str | None:
    """La ruta (``cambio.profesores[0]``) del primer texto de ``valor`` (el cuerpo JSON ya leído) que
    trae un sustituto UTF-16 suelto (U+D800 a U+DFFF), en un valor o en una clave; ``None`` si no hay.

    JSON los admite escritos como ``\\ud800``, pero un texto con uno no se puede escribir en UTF-8: si
    se guardara, el escenario ya no se podría leer por la API (500). Una clave que no parece un nombre
    de campo no se repite, como en el mensaje del 422."""
    if isinstance(valor, str):
        return (ruta or "el pedido") if _SUSTITUTO.search(valor) else None
    if isinstance(valor, Mapping):
        for clave, dentro in valor.items():
            if isinstance(clave, str) and _SUSTITUTO.search(clave):
                return f"una clave de {ruta}" if ruta else "una clave del pedido"
            if _NOMBRE.fullmatch(str(clave)):
                aqui = f"{ruta}.{clave}" if ruta else str(clave)
            else:
                aqui = f"un campo de {ruta}" if ruta else "un campo"
            encontrada = ruta_con_sustituto(dentro, aqui)
            if encontrada:
                return encontrada
        return None
    if isinstance(valor, list | tuple):
        for i, dentro in enumerate(valor):
            encontrada = ruta_con_sustituto(dentro, f"{ruta or 'el pedido'}[{i}]")
            if encontrada:
                return encontrada
    return None


def _campo(loc: Sequence[Any]) -> str:
    """El nombre del campo: el último nombre de ``loc`` que no es la ubicación ni la etiqueta del cambio;
    con su posición si es de una lista («profesores[2]»)."""
    partes = list(loc[1:]) if loc and loc[0] in _UBICACIONES else list(loc)  # solo la del principio
    nombre, posicion = "", None
    for x in partes:
        if isinstance(x, int):
            posicion = x
        else:
            nombre, posicion = str(x), None
    if nombre and not _NOMBRE.fullmatch(nombre):
        nombre = "un campo"
    nombre = nombre or "el pedido"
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
        texto = texto if texto.endswith(".") else texto + "."
        return texto if campo == "el pedido" else f"{campo}: {texto}"  # revisión 13h: que nombre el campo
    return f"{campo} no es válido."


def mensaje_de_validacion(errores: Sequence[Mapping[str, Any]]) -> str:
    """«Pedido mal formado: …» con el primer error y, si hay más, cuántos."""
    if not errores:
        return "Pedido mal formado."
    resto = len(errores) - 1
    extra = "" if not resto else (" Hay 1 error más." if resto == 1 else f" Hay {resto} errores más.")
    return "Pedido mal formado: " + _frase(errores[0]) + extra
