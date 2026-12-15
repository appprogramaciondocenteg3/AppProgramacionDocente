"""Lectura del XLSX: hojas → matrices de valores, y ayudantes de tipos y encabezados.

La importación recibe los bytes del archivo y nunca lo guarda. Se abre con
``data_only=True``: de una fórmula se toma el último valor que calculó Sheets.
specs/importacion/SPEC.md, «Hojas».
"""

from __future__ import annotations

import datetime as dt
import io
import math
import re
import unicodedata
import zipfile
import zlib
from xml.parsers import expat
from collections.abc import Callable
from typing import Any

from motor.catalogo import letra_columna

LIMITE_CELDAS = 2_000_000  # [PROP] SPEC importacion, «Límites»
# Revisión de la 13a, H1 [PROP]: antes de que openpyxl abra nada (lee enteras las partes que no
# son hojas y arma cada fila completa en memoria).
LIMITE_DESCOMPRIMIDO = 256 * 1024 * 1024  # bytes de XML, suma de lo que declara el zip
LIMITE_ELEMENTOS = 5_000_000  # elementos XML de todo el archivo
MAX_CELDAS_FILA = 16_384  # columnas de una hoja de Excel (A…XFD): ninguna fila legítima tiene más

Matriz = list[list[Any]]

_TIPOS_FECHA = (dt.datetime, dt.date, dt.time, dt.timedelta)
_MARCAS = re.compile("[̀-ͯ]")
_ESPACIOS = re.compile(r"\s+")
# Número como texto, como lo lee el motor (parseFloat de JS tras cambiar la coma): solo dígitos
# ASCII; nada de «nan», «inf», «1_000» ni dígitos de otros alfabetos, que float() sí acepta (H2).
_NUMERO = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?", re.ASCII)


class ArchivoIlegible(Exception):
    """El archivo no es un XLSX que se pueda leer."""


class ArchivoDemasiadoGrande(Exception):
    """Las hojas leídas pasan de ``LIMITE_CELDAS``."""


def abrir_libro(contenido: bytes, elegir: Callable[[list[str]], set[str]] | None = None,
                limite_celdas: int = LIMITE_CELDAS) -> tuple[list[str], dict[str, Matriz]]:
    """Nombres de todas las hojas (en orden) y la matriz de las que ``elegir`` escoge.

    ``elegir`` recibe los nombres del libro y devuelve los que se leen (``None``: todas).
    Las demás no se recorren: PREDICCION, con sus ~25 700 filas, no cuenta para el límite.
    Cada fila se recorta a su última celda con valor y se quitan las filas vacías del
    final. Lanza ``ArchivoIlegible`` o ``ArchivoDemasiadoGrande``.
    """
    from openpyxl import load_workbook  # import local: solo la importación lo necesita
    from openpyxl.utils.exceptions import InvalidFileException

    revisar_paquete(contenido)
    try:
        libro = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
    except (zipfile.BadZipFile, InvalidFileException, KeyError, ValueError, OSError, TypeError) as e:
        raise ArchivoIlegible(str(e) or type(e).__name__) from e
    try:
        nombres = list(libro.sheetnames)
        leer = elegir(nombres) if elegir is not None else None
        hojas: dict[str, Matriz] = {}
        celdas = 0
        for nombre in nombres:
            if leer is not None and nombre not in leer:
                continue
            filas: Matriz = []
            hoja = libro[nombre]
            if hasattr(hoja, "reset_dimensions"):
                hoja.reset_dimensions()  # H1: no rellenar hasta la dimensión que declara el archivo
            for valores in hoja.iter_rows(values_only=True):
                celdas += max(1, len(valores))  # H1: antes de recortar; una fila vacía también cuenta
                if celdas > limite_celdas:
                    raise ArchivoDemasiadoGrande(nombre)
                fila = list(valores)
                while fila and _vacia(fila[-1]):
                    fila.pop()
                filas.append(fila)
            while filas and not filas[-1]:
                filas.pop()
            hojas[nombre] = filas
        return nombres, hojas
    except (ArchivoDemasiadoGrande, ArchivoIlegible):
        raise
    except Exception as e:  # noqa: BLE001 — un XLSX dañado puede fallar de muchas formas
        raise ArchivoIlegible(str(e) or type(e).__name__) from e
    finally:
        libro.close()


def revisar_paquete(contenido: bytes) -> None:
    """Revisa el zip antes de abrirlo con openpyxl (revisión de la 13a, H1).

    El tamaño descomprimido que declara cada parte es un tope real (``zipfile`` no lee más y
    falla por CRC si mintió). Luego recorre cada parte con expat, sin armar árbol: sin DTD ni
    entidades, a lo más ``LIMITE_ELEMENTOS`` elementos y ``MAX_CELDAS_FILA`` celdas por fila.
    Una parte que no es XML (una imagen) se deja pasar: openpyxl dirá si la necesitaba.
    Lanza ``ArchivoIlegible`` o ``ArchivoDemasiadoGrande``.
    """
    try:
        archivo = zipfile.ZipFile(io.BytesIO(contenido))
    except (zipfile.BadZipFile, ValueError, OSError) as e:
        raise ArchivoIlegible(str(e) or type(e).__name__) from e
    with archivo:
        partes = archivo.infolist()
        if sum(p.file_size for p in partes) > LIMITE_DESCOMPRIMIDO:
            raise ArchivoDemasiadoGrande("")
        total = 0
        for parte in partes:
            total = _contar_elementos(archivo, parte, total)


def _contar_elementos(archivo: zipfile.ZipFile, parte: zipfile.ZipInfo, total: int) -> int:
    estado = {"total": total, "celdas": 0, "en_fila": False}

    def inicio(nombre: str, _atributos: Any) -> None:
        local = nombre.rpartition(":")[2]
        estado["total"] += 1
        if estado["total"] > LIMITE_ELEMENTOS:
            raise ArchivoDemasiadoGrande("")
        if local == "row":
            estado["celdas"], estado["en_fila"] = 0, True
        elif local == "c" and estado["en_fila"]:
            estado["celdas"] += 1
            if estado["celdas"] > MAX_CELDAS_FILA:
                raise ArchivoDemasiadoGrande("")

    def fin(nombre: str) -> None:
        if nombre.rpartition(":")[2] == "row":
            estado["en_fila"] = False

    def prohibido(*_: Any) -> None:
        raise ArchivoIlegible("DTD o entidades en " + parte.filename)

    lector = expat.ParserCreate()
    lector.StartElementHandler = inicio
    lector.EndElementHandler = fin
    lector.StartDoctypeDeclHandler = prohibido
    lector.EntityDeclHandler = prohibido
    try:
        with archivo.open(parte) as fuente:
            while bloque := fuente.read(1 << 20):
                lector.Parse(bloque, False)
            lector.Parse(b"", True)
    except expat.ExpatError:
        pass
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError, OSError) as e:
        raise ArchivoIlegible(str(e) or type(e).__name__) from e
    return estado["total"]


def _vacia(v: Any) -> bool:
    return v is None or v == ""


def es_fecha(v: Any) -> bool:
    """Fecha, hora o duración: lo que Sheets guarda cuando convierte «1-2» en 1 de febrero (B-22)."""
    return isinstance(v, _TIPOS_FECHA)


def tipo_permitido(v: Any) -> bool:
    """Lo único que recibe el motor: ``str``, ``int``, ``float``, ``bool`` o ``None`` (paso 0 de catalogo-grilla).

    Un ``float`` no finito (``1e999`` en el XML) no lo es: ni Sheets ni JSON lo escriben (H2).
    """
    if isinstance(v, float):
        return math.isfinite(v)
    return v is None or isinstance(v, (str, int, bool))


def es_vacia(v: Any) -> bool:
    """Celda sin valor: ``None`` o texto en blanco."""
    return v is None or (isinstance(v, str) and not v.strip())


def es_numero_o_vacio(v: Any) -> bool:
    """Número, vacío o texto que se lee como número (``"0,5"``, ``" 3 "``) [PROP]."""
    if es_vacia(v):
        return True
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return tipo_permitido(v)
    if isinstance(v, str):
        t = v.strip().replace(",", ".", 1)
        return _NUMERO.fullmatch(t) is not None and math.isfinite(float(t))
    return False


def texto_de_celda(v: Any) -> str:
    """El valor de una celda para mostrarlo en el informe; una fecha, como «03-02-2026» (día-mes-año),
    con la hora solo si no es medianoche."""
    if v is None:
        return ""
    if isinstance(v, dt.date):  # también datetime
        fecha = f"{v.day:02d}-{v.month:02d}-{v.year:04d}"
        hora = v.time() if isinstance(v, dt.datetime) else dt.time()
        return fecha if hora == dt.time() else f"{fecha} {hora.isoformat('seconds')}"
    if isinstance(v, dt.time):
        return v.isoformat("seconds")
    return str(v)


def referencia(fila: int, columna: int) -> str:
    """Índices 0-based → referencia de celda de la hoja: (6, 3) → «D7»."""
    return f"{letra_columna(columna)}{fila + 1}"


def encabezado_normal(v: Any) -> str:
    """Encabezado comparable: mayúsculas, sin tildes y con los espacios colapsados [PROP]."""
    if not isinstance(v, str):
        v = "" if v is None or es_fecha(v) else str(v)
    t = unicodedata.normalize("NFD", v.upper())
    return _ESPACIOS.sub(" ", _MARCAS.sub("", t)).strip()


def celda(fila: list[Any], c: int) -> Any:
    """``fila[c]`` o ``None`` fuera de rango."""
    return fila[c] if 0 <= c < len(fila) else None
