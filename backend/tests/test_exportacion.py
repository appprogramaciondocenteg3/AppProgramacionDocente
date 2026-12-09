"""Exportación provisional [PROP]: criterio 7 de specs/importacion/SPEC.md (ida y vuelta)."""

import io
from dataclasses import replace
from pathlib import Path

import openpyxl
import pytest

from app.contenedor import Contenedor
from app.exportacion.formato_prop import FORMATOS, FormatoCsvZip, FormatoXlsx, tablas
from app.importacion.formato_prop import COLUMNAS
from app.importacion.fuente import FuenteArchivos
from motor.aplicacion.escenario import Escenario
from motor.dominio.config import Config
from motor.dominio.semana import id_bloque

DEMO = Path(__file__).resolve().parents[2] / "fixtures" / "escenario-demo"


def _importado() -> tuple[Contenedor, Escenario]:
    contenedor = Contenedor.en_memoria()
    archivos = [(p.name, p.read_bytes()) for p in sorted(DEMO.glob("*.csv"))]
    resultado = contenedor.importar_datos.ejecutar(FuenteArchivos(archivos), Config(replicas=20))
    assert resultado.escenario is not None
    return contenedor, resultado.escenario


def _movido() -> tuple[Contenedor, Escenario]:
    """El demo con una clase movida a un bloque donde su misma sala está libre."""
    contenedor, e = _importado()
    datos, cat = e.datos, e.simulacion.catalogo
    entrada = next(x for x in cat.entradas if not x.replica and x.sala_columna == "D-101")
    ocupados = {id_bloque(c.bloque) for c in datos.clases if c.sala == "D-101"}
    hasta = next(b for b in range(35) if b not in ocupados and b not in cat.bloques_por_paralelo[entrada.paralelo]
                 and b != 24)
    r = contenedor.aplicar_movimiento.ejecutar(e.id, 1, entrada.paralelo, entrada.bloque, hasta, "D-101")
    assert r.escenario.version == 2
    return contenedor, r.escenario


@pytest.mark.parametrize("formato", ["csv", "xlsx"])
def test_7_exportar_y_volver_a_importar_da_los_mismos_datos(formato: str) -> None:
    contenedor, movido = _movido()
    archivo = contenedor.exportar.ejecutar(movido.id, FORMATOS[formato])
    assert archivo.nombre == f"horario-v2.{FORMATOS[formato].extension}"
    lectura = FuenteArchivos([(archivo.nombre, archivo.contenido)]).leer()
    assert lectura.datos == movido.datos
    assert [p.gravedad for p in lectura.informe] == ["aviso"]  # solo Lab D-1 sin capacidad


def test_cada_fila_tiene_las_columnas_de_su_encabezado() -> None:
    _, e = _importado()
    for nombre, filas in tablas(e.datos):
        obligatorias, opcionales = COLUMNAS[nombre]
        assert filas[0] == list(obligatorias + opcionales)
        assert {len(f) for f in filas} == {len(filas[0])}


def test_las_tablas_opcionales_que_no_se_importaron_no_se_exportan() -> None:
    _, e = _importado()
    sin_listas = replace(e.datos, asignaturas=None, paralelos=None, disponibilidad=None, profesores=())
    assert [n for n, _ in tablas(sin_listas)] == ["bloques", "salas", "clases", "prediccion"]


def test_el_zip_es_reproducible() -> None:
    _, e = _importado()
    assert FormatoCsvZip().escribir(e.datos) == FormatoCsvZip().escribir(e.datos)


def test_un_texto_que_parece_formula_se_exporta_como_texto() -> None:
    _, e = _importado()
    trampa = '=HYPERLINK("http://ejemplo.invalid","x")'
    datos = replace(e.datos, clases=(replace(e.datos.clases[0], paralelo=trampa), *e.datos.clases[1:]))
    libro = openpyxl.load_workbook(io.BytesIO(FormatoXlsx().escribir(datos)))
    celda = libro["clases"]["A2"]
    assert (celda.value, celda.data_type) == (trampa, "s")
