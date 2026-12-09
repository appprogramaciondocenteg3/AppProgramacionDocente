"""Lectores de archivos tabulares, registrados por extensión (patrón estrategia).

No conocen las columnas del formato: solo convierten un archivo en tablas de texto (B-22: todo se
lee como texto). Agregar un formato es registrar un lector nuevo en ``LECTORES``.
"""

import csv
import io
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import PurePath

from motor.aplicacion.puertos.archivos import Problema


@dataclass(frozen=True)
class Fila:
    numero: int  # como en una planilla: la 1 es el encabezado
    valores: dict[str, str]  # encabezado (en minúsculas, sin espacios en los extremos) → texto


@dataclass(frozen=True)
class Tabla:
    nombre: str  # «clases»: el nombre del archivo CSV o de la hoja del XLSX
    archivo: str  # para el informe: «clases.csv» o «horario.xlsx › clases»
    encabezado: list[str]
    filas: list[Fila]


@dataclass
class Leido:
    tablas: list[Tabla] = field(default_factory=list)
    problemas: list[Problema] = field(default_factory=list)


def _tabla(nombre: str, archivo: str, filas: list[list[str]], inicio: int = 1) -> Tabla:
    """Primera fila no vacía = encabezado. Las filas vacías se saltan (Excel deja algunas al final)."""
    while filas and not any(v.strip() for v in filas[0]):
        filas, inicio = filas[1:], inicio + 1
    if not filas:
        return Tabla(nombre, archivo, [], [])
    encabezado = [v.strip().lower() for v in filas[0]]
    datos = []
    for i, f in enumerate(filas[1:], start=inicio + 1):
        if any(v.strip() for v in f):
            datos.append(Fila(i, {c: (f[j] if j < len(f) else "") for j, c in enumerate(encabezado) if c}))
    return Tabla(nombre, archivo, encabezado, datos)


def leer_csv(nombre_archivo: str, contenido: bytes) -> Leido:
    """CSV en UTF-8 (con o sin BOM) o, si no lo es, Windows-1252. Separador: coma, punto y coma o tabulador."""
    leido = Leido()
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = contenido.decode("cp1252", errors="replace")
        leido.problemas.append(Problema(nombre_archivo, None, None,
                                        "El archivo no está en UTF-8: se leyó como Windows-1252", "aviso"))
    primera = texto.split("\n", 1)[0]
    separador = max([",", ";", "\t"], key=primera.count)
    filas = list(csv.reader(io.StringIO(texto, newline=""), delimiter=separador))
    leido.tablas.append(_tabla(PurePath(nombre_archivo).stem.strip().lower(), nombre_archivo, filas))
    return leido


def _texto_de_celda(valor: object) -> str:
    """Celda de XLSX → texto, como se vería escrita: 3.0 → «3», VERDADERO → «true»."""
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    if isinstance(valor, datetime | date | time):
        return valor.isoformat()
    return str(valor)


def leer_xlsx(nombre_archivo: str, contenido: bytes) -> Leido:
    """Un XLSX con una hoja por tabla; el nombre de la hoja es el de la tabla."""
    import openpyxl  # solo se carga si llega un XLSX

    leido = Leido()
    try:
        libro = openpyxl.load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
    except Exception:  # noqa: BLE001 - cualquier archivo dañado se informa, nunca se cae la importación
        leido.problemas.append(Problema(nombre_archivo, None, None, "No se pudo abrir como XLSX", "bloquea"))
        return leido
    try:
        for hoja in libro.worksheets:
            filas = [[_texto_de_celda(v) for v in fila] for fila in hoja.iter_rows(values_only=True)]
            leido.tablas.append(_tabla(hoja.title.strip().lower(), f"{nombre_archivo} › {hoja.title}", filas))
    finally:
        libro.close()
    return leido


MAX_DESCOMPRIMIDO = 50 * 1024 * 1024  # 50 MB: un horario real pesa mucho menos
MAX_ARCHIVOS_ZIP = 50


def leer_zip(nombre_archivo: str, contenido: bytes) -> Leido:
    """Un ZIP con un CSV por tabla, como el que produce la exportación. Se ignoran las carpetas."""
    leido = Leido()
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as z:
            csvs = [i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith(".csv")]
            if len(csvs) > MAX_ARCHIVOS_ZIP or sum(i.file_size for i in csvs) > MAX_DESCOMPRIMIDO:
                leido.problemas.append(Problema(nombre_archivo, None, None, "El ZIP es demasiado grande", "bloquea"))
                return leido
            for info in csvs:
                parcial = leer_csv(PurePath(info.filename).name, z.read(info))
                for tabla in parcial.tablas:
                    leido.tablas.append(Tabla(tabla.nombre, f"{nombre_archivo} › {tabla.archivo}", tabla.encabezado,
                                              tabla.filas))
                leido.problemas.extend(parcial.problemas)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError):
        leido.problemas.append(Problema(nombre_archivo, None, None, "No se pudo abrir como ZIP", "bloquea"))
    return leido


LECTORES: dict[str, Callable[[str, bytes], Leido]] = {".csv": leer_csv, ".xlsx": leer_xlsx, ".zip": leer_zip}


def leer_archivo(nombre_archivo: str, contenido: bytes) -> Leido:
    lector = LECTORES.get(PurePath(nombre_archivo).suffix.lower())
    if lector is None:
        motivo = f"Formato no admitido: se ignora el archivo (se aceptan {', '.join(sorted(LECTORES))})"
        return Leido(problemas=[Problema(nombre_archivo, None, None, motivo, "aviso")])
    return lector(nombre_archivo, contenido)
