"""El único lugar que habla con la API de Claude. specs/historico-ia/SPEC.md.

Al registro solo van el estado, el tipo de error y el id del pedido: el mensaje de un error puede repetir la pregunta.
"""

from __future__ import annotations

import logging
import os
from typing import Any, NamedTuple

import anthropic

_DIRECCION = "https://api.anthropic.com"  # fija: si no, la cambia una variable de otro proyecto de la cuenta
_SEGUNDOS = 60.0  # con la revisión del script, bajo los 100 s de la dirección pública

_registro = logging.getLogger(__name__)
for _nombre in ("anthropic", "httpx2"):  # con ANTHROPIC_LOG=debug escribirían el pedido entero
    logging.getLogger(_nombre).setLevel(logging.WARNING)


class Respuesta(NamedTuple):
    texto: str | None  # None: no quiso responder o quedó a medias
    entrada: int  # tokens
    salida: int  # tokens, con el razonamiento


class ErrorProveedor(Exception):
    """``cobrado``: si pudo cobrarse, porque el pedido salió y no se sabe cómo terminó."""

    def __init__(self, *, llave_rechazada: bool = False, cobrado: bool = False) -> None:
        super().__init__("la IA no respondió")
        self.llave_rechazada = llave_rechazada
        self.cobrado = cobrado


def pedir(llave: str, pedido: dict[str, Any], transporte: anthropic.DefaultHttpxClient | None = None) -> Respuesta:
    """Un pedido, sin reintentos: se pagaría dos veces. ``transporte`` es para las pruebas."""
    os.environ.pop("ANTHROPIC_CUSTOM_HEADERS", None)  # el SDK agregaría las cabeceras, y la llave, de otro proyecto
    try:
        with anthropic.Anthropic(api_key=llave, base_url=_DIRECCION, timeout=_SEGUNDOS, max_retries=0,
                                 open_telemetry=False, http_client=transporte) as cliente:
            r = cliente.messages.create(**pedido)
        texto = next((b.text for b in reversed(r.content) if b.type == "text"), None)
        if r.stop_reason != "end_turn":
            _registro.warning("ia: terminó con %s", r.stop_reason)
            texto = None
        return Respuesta(texto, r.usage.input_tokens, r.usage.output_tokens)
    except anthropic.APIStatusError as e:
        _registro.warning("ia: estado %s, %s, pedido %s", e.status_code, e.type, e.request_id)
        raise ErrorProveedor(llave_rechazada=e.status_code in (401, 403)) from None
    except Exception as e:  # sin conexión, tiempo agotado o una respuesta que no se entiende
        _registro.warning("ia: %s", type(e).__name__)
        raise ErrorProveedor(cobrado=True) from None
