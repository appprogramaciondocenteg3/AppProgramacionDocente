"""Los archivos de exportar (Sesión 13c2): XLSX con una hoja por tabla, o CSV de una tabla.

Sin reglas de negocio: escribe las filas que arma ``exportar``. Dos cuidados [PROP]:

- **Nada se vuelve fórmula.** Un texto importado que empieza con «=» sería una fórmula al abrirlo: en
  el XLSX se guarda como texto; en el CSV, que no tiene tipos, lleva un apóstrofo delante.
- **El mismo escenario da los mismos bytes.** Las fechas del libro son las de la última versión del
  escenario y las del ZIP, fijas: exportar dos veces da el mismo archivo. specs/escenario-exportar.
"""

from __future__ import annotations

import csv
import io
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font

Celda = str | int | float
_FECHA_ZIP = (1980, 1, 1, 0, 0, 0)  # la mínima del formato ZIP
_INICIO_FORMULA = ("=", "+", "-", "@", "\t", "\r")  # lo que una planilla lee como fórmula (OWASP)
_NEGRITA = Font(bold=True)
_ANCHO_MAXIMO = 60


@dataclass(frozen=True)
class Tabla:
    """Una tabla exportable: ``hoja`` es su nombre en el XLSX (hasta 31 caracteres); ``encabezados``,
    los índices de las filas que son encabezado (van en negrita)."""

    hoja: str
    filas: list[list[Celda]]
    encabezados: tuple[int, ...] = field(default=(0,))


def _texto_xlsx(v: str) -> str:
    """Sin los caracteres de control que el XLSX no admite (openpyxl los rechaza)."""
    return ILLEGAL_CHARACTERS_RE.sub("", v)


def xlsx(tablas: Sequence[Tabla], fecha: datetime) -> bytes:
    """Un libro con una hoja por tabla, en orden. ``fecha``: la de creación y modificación del libro."""
    libro = Workbook()
    libro.remove(libro.active)  # type: ignore[arg-type]
    libro.properties.creator = "Programación Docente"
    libro.properties.created = libro.properties.modified = fecha.replace(tzinfo=None, microsecond=0)
    for t in tablas:
        hoja = libro.create_sheet(t.hoja)
        anchos: dict[int, int] = {}
        for i, fila in enumerate(t.filas, 1):
            for j, v in enumerate(fila, 1):
                celda = hoja.cell(row=i, column=j)
                if isinstance(v, str):
                    celda.value = _texto_xlsx(v)
                    celda.data_type = "s"  # texto aunque empiece con «=»
                else:
                    celda.value = v
                if i - 1 in t.encabezados:
                    celda.font = _NEGRITA
                largo = max((len(x) for x in str(v).split("\n")), default=0)
                anchos[j] = max(anchos.get(j, 0), largo)
        for j, largo in anchos.items():
            hoja.column_dimensions[hoja.cell(row=1, column=j).column_letter].width = min(max(largo, 8) + 2, _ANCHO_MAXIMO)
    salida = io.BytesIO()
    libro.save(salida)
    return _zip_fijo(salida.getvalue(), fecha)


def _zip_fijo(contenido: bytes, fecha: datetime) -> bytes:
    """El mismo ZIP con fechas fijas: openpyxl usa la hora actual en cada entrada y en ``core.xml``."""
    marca = fecha.strftime("%Y-%m-%dT%H:%M:%SZ").encode()
    entrada, salida = zipfile.ZipFile(io.BytesIO(contenido)), io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for info in entrada.infolist():
            datos = entrada.read(info.filename)
            if info.filename == "docProps/core.xml":
                datos = _fechas_core(datos, marca)
            z.writestr(zipfile.ZipInfo(info.filename, _FECHA_ZIP), datos, zipfile.ZIP_DEFLATED)
    return salida.getvalue()


def _fechas_core(xml: bytes, marca: bytes) -> bytes:
    """``dcterms:created`` y ``dcterms:modified`` con ``marca`` (openpyxl pone ``modified`` al guardar)."""
    for etiqueta in (b"dcterms:created", b"dcterms:modified"):
        inicio = xml.find(b"<" + etiqueta)
        if inicio < 0:
            continue
        abre = xml.index(b">", inicio) + 1
        cierra = xml.index(b"</" + etiqueta, abre)
        xml = xml[:abre] + marca + xml[cierra:]
    return xml


def _texto_csv(v: Celda) -> str:
    if not isinstance(v, str):
        return str(v)
    return "'" + v if v.startswith(_INICIO_FORMULA) else v


def csv_de(tabla: Tabla, separador: str = ",") -> bytes:
    """La tabla en CSV: UTF-8 con BOM (Excel reconoce las tildes), comillas donde hacen falta y fin de
    línea ``\\r\\n``. Una celda con varias líneas va entre comillas."""
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=separador, lineterminator="\r\n")
    for fila in tabla.filas:
        escritor.writerow([_texto_csv(v) for v in fila])
    return ("\ufeff" + salida.getvalue()).encode("utf-8")


__all__ = ["Celda", "Tabla", "csv_de", "xlsx"]
