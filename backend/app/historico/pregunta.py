"""Lo que se envía a la IA: las reglas, la descripción de las vistas y la pregunta. Nunca filas ni valores.

Este módulo no recibe la base: no puede leerla. specs/historico-ia/SPEC.md, secciones 1 y 2.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from functools import cache
from typing import Any

from app.escenarios.modelo import ErrorEscenario
from app.historico import consola
from app.rut import trae_rut

LARGO_PREGUNTA = 2000  # caracteres [PROP]
MAX_SALIDA = 8000  # tokens: el razonamiento y el script. Es también lo que se reserva del tope

_INSTRUCCIONES = f"""\
Escribes consultas SQL para el histórico de horarios de una universidad. Una persona de la coordinación hace una \
pregunta y tú entregas la consulta que la responde. Ella la lee, la corrige si quiere y la corre: tú no la corres ni \
ves los datos.

La base es SQLite. La consola donde se corre solo acepta:
- Una sola consulta, que empiece con SELECT o con WITH. Nada que escriba, ni PRAGMA ni ATTACH.
- Sin parámetros («?» o «:nombre»): los valores van escritos en la consulta.
- Las vistas de <esquema>. Las tablas internas, que empiezan con «t_», no se usan: también tienen las cargas \
reemplazadas y repiten las cifras.
- Las funciones de <funciones>. Ninguna otra.
- Hasta {consola.FILAS} filas, {consola.COLUMNAS} columnas y {consola.SEGUNDOS:g} segundos.

Cómo leer los datos:
- Cada vista trae todos los periodos. Al unir dos vistas, une también por periodo, y agrupa o filtra por periodo.
- No sabes qué periodos ni qué valores hay. Si la pregunta dice «el último periodo» o «el anterior», calcúlalo con \
la vista cargas.
- Si la pregunta nombra algo que no calza justo con una clave, como el nombre de una sala, búscalo con LIKE.
- Respeta la unidad de cada columna. Lo que ya está dividido por R no se divide de nuevo, y un identificador no se \
suma.
- NULL es un dato que falta, no un 0.

Qué respondes:
- «sql»: la consulta. Empieza con un comentario («--») que dice qué muestra, en qué unidad y qué supusiste. Las \
columnas del resultado llevan un nombre claro en español.
- «motivo»: vacío si entregas una consulta. Si la pregunta no se puede responder con estas vistas, deja «sql» vacío \
y explica aquí, en una o dos frases, qué dato falta. No entregues una consulta que responde otra cosa."""

_FORMATO = {"type": "json_schema", "schema": {
    "type": "object", "properties": {"sql": {"type": "string"}, "motivo": {"type": "string"}},
    "required": ["sql", "motivo"], "additionalProperties": False}}


def _rechazo(codigo: str, mensaje: str) -> ErrorEscenario:
    return ErrorEscenario(422, codigo, mensaje)


def validar(pregunta: str) -> None:
    if not pregunta.strip():
        raise _rechazo("pregunta_vacia", "Escribe una pregunta.")
    if len(pregunta) > LARGO_PREGUNTA:
        raise _rechazo("pregunta_demasiado_larga", f"La pregunta pasa de {LARGO_PREGUNTA} caracteres.")
    try:
        pregunta.encode()
    except UnicodeEncodeError:  # medio carácter de UTF-16, que JSON sí deja escribir
        raise _rechazo("pregunta_invalida", "La pregunta tiene un carácter que no es válido.") from None
    if trae_rut(pregunta):
        raise _rechazo("pregunta_con_rut", "La pregunta parece traer un RUT y no se envió. Quítalo y pregunta de otra "
                                           "forma; el RUT puedes escribirlo tú en el script.")


@cache
def funciones() -> list[str]:
    """Las que permite la consola y además tiene el SQLite de este servidor."""
    with closing(sqlite3.connect(":memory:")) as con:
        hay = {nombre for (nombre,) in con.execute("SELECT name FROM pragma_function_list")}
    return sorted(consola.FUNCIONES & hay)


def armar(pregunta: str, modelo: str, esfuerzo: str) -> dict[str, Any]:
    """El cuerpo del pedido. Un ejemplo completo: specs/historico-ia/pedido-ejemplo.json."""
    esquema = json.dumps(consola.esquema(), ensure_ascii=False)
    return {
        "model": modelo,
        "max_tokens": MAX_SALIDA,
        "thinking": {"type": "adaptive"},
        "output_config": {"effort": esfuerzo, "format": _FORMATO},
        "system": f"{_INSTRUCCIONES}\n\n<funciones>\n{', '.join(funciones())}\n</funciones>\n\n<esquema>\n{esquema}\n</esquema>",
        "messages": [{"role": "user", "content": pregunta}],
    }
