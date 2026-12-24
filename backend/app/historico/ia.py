"""De la pregunta al script SQL (V-25): validar, reservar el gasto, pedir, ajustarlo y revisar el script.

La IA entrega el script y no lo corre. Ni la pregunta ni el script van a un registro: pueden nombrar a una persona.
specs/historico-ia/SPEC.md.
"""

from __future__ import annotations

import json
import math
import os
import re
import stat
import threading
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, NamedTuple

from app.carpetas import REPOSITORIO
from app.cuentas.base import Base
from app.escenarios.modelo import ErrorEscenario
from app.historico import claude, pregunta as pregunta_ia
from app.historico.consola import Consola
from app.historico.descripcion import VISTAS
from app.historico.gasto import Gasto, mes_actual

A_LA_VEZ = 2  # cada una ocupa un hilo del servidor mientras espera
Pedir = Callable[[str, dict[str, Any]], claude.Respuesta]

_ESFUERZOS = ("low", "medium", "high", "xhigh", "max")
_TABLA_INTERNA = re.compile(rf"\bt_(?:{'|'.join(VISTAS)})\b", re.IGNORECASE)
_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre")


class _Config(NamedTuple):
    llave: str
    modelo: str
    esfuerzo: str
    tope: int  # millonésimas de dólar
    precio_entrada: float  # dólares por millón de tokens: lo mismo que millonésimas por token
    precio_salida: float

    def costo(self, entrada: int, salida: int) -> int:
        return math.ceil(entrada * self.precio_entrada + salida * self.precio_salida)


def _sin_configurar(que: str) -> ErrorEscenario:
    return ErrorEscenario(503, "ia_sin_configurar", f"La IA no está configurada en el servidor: {que} "
                                                    "La consola funciona igual.")


def _leer_llave(ruta: str) -> str:
    """Se lee en cada pregunta: cambiarla o borrarla vale de inmediato. El mensaje no dice la ruta."""
    try:
        archivo = Path(ruta).expanduser().resolve()
        if archivo.is_relative_to(REPOSITORIO):
            raise _sin_configurar("el archivo de la llave está dentro del repositorio, que es público.")
        if os.name == "posix" and stat.S_IMODE(archivo.stat().st_mode) & 0o077:
            raise _sin_configurar("otros usuarios del servidor pueden leer la llave; falta «chmod 600».")
        llave = archivo.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        raise _sin_configurar("falta la llave.") from None
    except (OSError, ValueError, RuntimeError):
        raise _sin_configurar("no se pudo leer la llave.") from None
    if not re.fullmatch(r"[!-~]+", llave):
        raise _sin_configurar("el archivo de la llave está vacío o trae algo más que la llave.")
    return llave


def _configurar(entorno: Mapping[str, str]) -> _Config:
    def texto(nombre: str) -> str:
        valor = entorno.get(nombre, "").strip()
        if not valor:
            raise _sin_configurar(f"falta {nombre}.")
        return valor

    def numero(nombre: str, *, cero: bool = False) -> float:
        try:
            valor = float(texto(nombre))
        except ValueError:
            valor = math.nan
        if not math.isfinite(valor) or valor < 0 or (valor == 0 and not cero):
            raise _sin_configurar(f"{nombre} tiene que ser un número, con punto decimal.")
        return valor

    esfuerzo = texto("IA_ESFUERZO")
    if esfuerzo not in _ESFUERZOS:
        raise _sin_configurar(f"IA_ESFUERZO tiene que ser uno de estos: {', '.join(_ESFUERZOS)}.")
    return _Config(modelo=texto("IA_MODELO"), esfuerzo=esfuerzo, tope=int(numero("IA_TOPE_USD", cero=True) * 1_000_000),
                   precio_entrada=numero("IA_PRECIO_ENTRADA"), precio_salida=numero("IA_PRECIO_SALIDA"),
                   llave=_leer_llave(texto("IA_LLAVE")))


def _sin_script(detalle: str) -> ErrorEscenario:
    return ErrorEscenario(422, "ia_sin_script", f"La IA no entregó un script. {detalle}")


def _tope_alcanzado(tope: int) -> ErrorEscenario:
    siguiente = _MESES[int(mes_actual()[5:]) % 12]
    dolares = f"{tope / 1_000_000:g}".replace(".", ",")
    return ErrorEscenario(409, "ia_tope_alcanzado",
                          f"Se alcanzó el tope de gasto de la IA de este mes (US${dolares}). Se puede preguntar de "
                          f"nuevo desde el 1 de {siguiente}. La consola funciona igual.")


class Ia:
    def __init__(self, base: Base, consola: Consola, entorno: Mapping[str, str], pedir: Pedir = claude.pedir) -> None:
        """``base`` es la de ``app.db``: ahí se anota el gasto. ``pedir`` se cambia en las pruebas."""
        self._gasto = Gasto(base)
        self._consola = consola
        self._entorno = entorno
        self._pedir = pedir
        self._turnos = threading.BoundedSemaphore(A_LA_VEZ)

    def responder(self, pregunta: str) -> dict[str, Any]:
        pregunta_ia.validar(pregunta)
        config = _configurar(self._entorno)
        if not self._turnos.acquire(blocking=False):
            raise ErrorEscenario(409, "ia_ocupada", "La IA está respondiendo otras preguntas. Espera unos segundos y "
                                                    "vuelve a intentarlo.")
        try:
            sql = self._leer(self._preguntar(config, pregunta))
            return {"sql": sql, "aviso": self._revisar(sql)}
        finally:
            self._turnos.release()

    def _preguntar(self, config: _Config, pregunta: str) -> str | None:
        pedido = pregunta_ia.armar(pregunta, config.modelo, config.esfuerzo)
        # Un token nunca es menos de un byte: los del pedido no pasan de su largo.
        maximo = config.costo(len(json.dumps(pedido, ensure_ascii=False).encode()), pregunta_ia.MAX_SALIDA)
        mes = self._gasto.reservar(maximo, config.tope)
        if mes is None:
            raise _tope_alcanzado(config.tope)
        try:
            r = self._pedir(config.llave, pedido)
        except claude.ErrorProveedor as e:
            if not e.cobrado:
                self._gasto.ajustar(mes, maximo, 0)
            if e.llave_rechazada:
                raise ErrorEscenario(503, "ia_llave_rechazada", "Claude no aceptó la llave del servidor. Hay que revisarla o "
                                                                "poner otra. La consola funciona igual.") from None
            raise ErrorEscenario(503, "ia_no_disponible", "La IA no respondió. Espera un momento y vuelve a intentarlo. "
                                                          "La consola funciona igual.") from None
        self._gasto.ajustar(mes, maximo, config.costo(r.entrada, r.salida))
        return r.texto

    @staticmethod
    def _leer(texto: str | None) -> str:
        try:
            cuerpo = json.loads(texto or "")
            sql, motivo = cuerpo["sql"].strip(), cuerpo["motivo"].strip()
            (sql + motivo).encode()  # medio carácter de UTF-16 no cabe en la respuesta: sería un 500
        except (ValueError, KeyError, TypeError, AttributeError):
            raise _sin_script("Prueba con una pregunta más corta o más precisa.") from None
        if not sql:
            raise _sin_script(motivo or "Prueba con una pregunta más precisa.")
        return str(sql)

    def _revisar(self, sql: str) -> dict[str, str] | None:
        """Qué decirle a la persona antes de que lo corra. El script se entrega igual: ya se pagó."""
        try:
            self._consola.revisar(sql)
        except ErrorEscenario as e:
            if e.estado == 422:
                return e.cuerpo
            return {"codigo": "script_sin_revisar", "mensaje": "La consola no pudo revisar el script ahora. Al correrlo se "
                                                               "revisa de nuevo."}
        if _TABLA_INTERNA.search(sql):
            return {"codigo": "script_con_tablas_internas",
                    "mensaje": "El script lee tablas internas (t_…), que también tienen las cargas reemplazadas: las "
                               "cifras pueden salir repetidas. Usa la vista del mismo nombre, sin «t_»."}
        return None
