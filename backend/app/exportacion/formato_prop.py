"""Exporta un ``DatosSemestre`` con las tablas del formato provisional [PROP], en CSV (ZIP) o XLSX.

Escribe las mismas columnas que lee ``app/importacion/formato_prop.py``, así que un horario
exportado se vuelve a importar tal cual: así se conserva el trabajo, porque v1 no tiene base de datos.
Las tablas opcionales que no se importaron (por ejemplo, ``asignaturas``) no se escriben: escribirlas
vacías cambiaría los filtros de R-CAT-02 al volver a importar.
"""

import csv
import io
import zipfile

from app.importacion.formato_prop import COLUMNAS
from motor.aplicacion.puertos.archivos import FormatoExportacion
from motor.dominio.modelo import DatosSemestre

Valor = str | int | bool | None
_FECHA_FIJA = (2026, 1, 1, 0, 0, 0)  # el ZIP no cambia si los datos no cambian


def tablas(datos: DatosSemestre) -> list[tuple[str, list[list[Valor]]]]:
    """Las tablas con su encabezado, en el orden de ``COLUMNAS``. Las clases van en el orden de los datos."""
    filas: dict[str, list[list[Valor]]] = {
        "bloques": [[b.etiqueta, b.fila_planilla, b.protegido] for b in datos.bloques],
        "salas": [[s.nombre, s.columna_planilla, s.capacidad, s.genesis, s.tipo, s.replica_de] for s in datos.salas],
        "clases": [[c.paralelo, c.bloque, c.sala, c.actividad, c.pide_a3] for c in datos.clases],
        "prediccion": [[i + 1, t] for i, t in enumerate(datos.prediccion)],
    }
    if datos.asignaturas is not None:
        filas["asignaturas"] = [[a.clave, a.nombre, a.semestre, a.tipo, a.carreras, datos.horas_taller.get(a.clave)]
                                for a in datos.asignaturas]
    if datos.paralelos is not None:
        filas["paralelos"] = [[p.paralelo, p.profesores] for p in datos.paralelos]
    if datos.profesores:
        filas["profesores"] = [[p.sigla, p.nombre, p.tipo] for p in datos.profesores]
    if datos.disponibilidad is not None:
        filas["disponibilidad"] = [[s, b] for b, siglas in datos.disponibilidad.items() for s in siglas]
    resultado: list[tuple[str, list[list[Valor]]]] = []
    for nombre, (obligatorias, opcionales) in COLUMNAS.items():
        if nombre in filas:
            resultado.append((nombre, [list(obligatorias + opcionales), *filas[nombre]]))
    return resultado


def _texto(v: Valor) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


class FormatoCsvZip:
    """Un ZIP con un CSV por tabla: UTF-8 con BOM (Excel lo abre con tildes), separado por comas."""

    extension = "zip"
    tipo_mime = "application/zip"

    def escribir(self, datos: DatosSemestre) -> bytes:
        salida = io.BytesIO()
        with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
            for nombre, filas in tablas(datos):
                texto = io.StringIO(newline="")
                csv.writer(texto, lineterminator="\r\n").writerows([[_texto(v) for v in f] for f in filas])
                z.writestr(zipfile.ZipInfo(f"{nombre}.csv", _FECHA_FIJA), "﻿" + texto.getvalue(),
                           compress_type=zipfile.ZIP_DEFLATED)
        return salida.getvalue()


class FormatoXlsx:
    """Un XLSX con una hoja por tabla. Los textos se escriben como texto, nunca como fórmula."""

    extension = "xlsx"
    tipo_mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def escribir(self, datos: DatosSemestre) -> bytes:
        from openpyxl import Workbook
        from openpyxl.cell import WriteOnlyCell

        libro = Workbook(write_only=True)
        for nombre, filas in tablas(datos):
            hoja = libro.create_sheet(nombre)
            for fila in filas:
                celdas = []
                for v in fila:
                    celda = WriteOnlyCell(hoja, value=v)
                    if isinstance(v, str):
                        celda.data_type = "s"  # «=…» queda como texto: un dato importado no se ejecuta
                    celdas.append(celda)
                hoja.append(celdas)
        salida = io.BytesIO()
        libro.save(salida)
        return salida.getvalue()


FORMATOS: dict[str, FormatoExportacion] = {"csv": FormatoCsvZip(), "xlsx": FormatoXlsx()}
