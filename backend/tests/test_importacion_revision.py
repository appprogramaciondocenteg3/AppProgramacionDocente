"""Revisión independiente de la Sesión 13a (specs/importacion, «Revisión»): H1 y H2.

H1: un XLSX pequeño no debe poder agotar la CPU ni la memoria antes de que actúe el límite
de celdas (dimensión declarada enorme, fila con millones de celdas, XML descomprimido enorme,
DTD). H2: un texto que Python lee como número pero JS no («nan», «inf», «1_0», dígitos no
ASCII) no es un número de la planilla. Solo archivos inventados, armados en memoria.
"""

from __future__ import annotations

import io
import math
import re
import time
import zipfile

import openpyxl
import pytest

from apoyo_importacion import MALLAS_MINIMA, planilla_minima
from app.importacion import importar_xlsx
from app.importacion import libro
from app.importacion.libro import ArchivoDemasiadoGrande, abrir_libro, es_numero_o_vacio, tipo_permitido
from app.importacion.listas import elegir_hoja_asignaturas

HOJA_MALLAS = "xl/worksheets/sheet2.xml"  # planilla_minima: HorariosYSalas, MALLAS, ALUMNOS


def _cambiar_parte(contenido: bytes, parte: str, cambio) -> bytes:
    """El mismo XLSX con el XML de ``parte`` pasado por ``cambio(texto) -> texto``."""
    entrada = zipfile.ZipFile(io.BytesIO(contenido))
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for info in entrada.infolist():
            datos = entrada.read(info.filename)
            if info.filename == parte:
                datos = cambio(datos.decode("utf-8")).encode("utf-8")
            z.writestr(info, datos)
    return salida.getvalue()


def _dimension(xml: str, ref: str) -> str:
    return re.sub(r'<dimension ref="[^"]*" ?/>', f'<dimension ref="{ref}"/>', xml)


def _filas_al_final(xml: str, filas: str) -> str:
    return xml.replace("</sheetData>", filas + "</sheetData>")


# --- H1: bombas de celdas y de zip ---

def test_defusedxml_activo_en_openpyxl() -> None:
    assert openpyxl.DEFUSEDXML is True


def test_dimension_declarada_enorme_no_se_recorre() -> None:
    """Antes: «A1:XFD60000» en MALLAS hacía recorrer 60 000 filas de 16 384 celdas (~50 s)."""
    xlsx = _cambiar_parte(planilla_minima(), HOJA_MALLAS, lambda x: _filas_al_final(
        _dimension(x, "A1:XFD60000"), '<row r="60000"><c r="A60000" t="inlineStr"><is><t>x</t></is></c></row>'))
    inicio = time.perf_counter()
    r = importar_xlsx(xlsx)
    assert time.perf_counter() - inicio < 5
    assert r.informe.cargada  # la fila 60 000 solo trae «x» en Clave: se lee como cualquier otra


def test_fila_con_mas_celdas_que_columnas_tiene_excel() -> None:
    """Antes: la dimensión declarada recortaba la fila después de armarla entera en memoria."""
    fila = '<row r="9">' + "<c><v>1</v></c>" * 20_000 + "</row>"
    xlsx = _cambiar_parte(planilla_minima(), HOJA_MALLAS, lambda x: _filas_al_final(x, fila))
    r = importar_xlsx(xlsx)
    assert [e.codigo for e in r.informe.errores] == ["archivo_demasiado_grande"]


def test_celdas_vacias_cuentan_para_el_limite() -> None:
    """Antes: el límite contaba las celdas después de quitar las vacías del final de la fila."""
    filas = "".join(f'<row r="{n}"><c r="CV{n}" t="inlineStr"><is><t></t></is></c></row>' for n in range(3, 203))
    xlsx = _cambiar_parte(planilla_minima(), HOJA_MALLAS, lambda x: _filas_al_final(_dimension(x, "A1:CV202"), filas))
    with pytest.raises(ArchivoDemasiadoGrande):
        abrir_libro(xlsx, lambda nombres: {"MALLAS"}, limite_celdas=10_000)  # 200 filas × 100 columnas


def test_xml_descomprimido_demasiado_grande(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(libro, "LIMITE_DESCOMPRIMIDO", 20_000)
    relleno = "<!--" + " " * 30_000 + "-->"
    xlsx = _cambiar_parte(planilla_minima(), HOJA_MALLAS, lambda x: x.replace("<sheetData>", relleno + "<sheetData>"))
    r = importar_xlsx(xlsx)
    assert [e.codigo for e in r.informe.errores] == ["archivo_demasiado_grande"]


def test_demasiados_elementos_xml(monkeypatch: pytest.MonkeyPatch) -> None:
    """También en las partes que no son hojas (estilos), que openpyxl lee enteras en memoria."""
    monkeypatch.setattr(libro, "LIMITE_ELEMENTOS", 5_000)
    xlsx = _cambiar_parte(planilla_minima(), "xl/styles.xml",
                          lambda x: x.replace("</styleSheet>", "<extLst>" + "<ext/>" * 6_000 + "</extLst></styleSheet>"))
    r = importar_xlsx(xlsx)
    assert [e.codigo for e in r.informe.errores] == ["archivo_demasiado_grande"]


def test_xml_con_dtd_es_ilegible() -> None:
    dtd = '<?xml version="1.0"?><!DOCTYPE w [<!ENTITY a "aaaaaaaaaa">]>'
    xlsx = _cambiar_parte(planilla_minima(), HOJA_MALLAS, lambda x: dtd + x.split("?>", 1)[-1] if x.startswith("<?xml")
                          else dtd + x)
    r = importar_xlsx(xlsx)
    assert [e.codigo for e in r.informe.errores] == ["archivo_ilegible"]


def test_fixture_sigue_igual_con_los_limites() -> None:
    from apoyo_importacion import PLANILLA_A
    assert importar_xlsx(PLANILLA_A.read_bytes()).resumen["clases"] == 18


# --- H2: números como los lee el motor (JS), no como los lee float() de Python ---

@pytest.mark.parametrize("texto", ["nan", "NaN", "inf", "-Infinity", "1_000", "١٢", "１２", "1e999", "0x10", "1.5."])
def test_texto_que_js_no_lee_como_numero(texto: str) -> None:
    assert not es_numero_o_vacio(texto)


@pytest.mark.parametrize("texto", ["1,5", " 3 ", "-2.5e1", ".5", "5.", "+4", "0,25"])
def test_texto_con_numero(texto: str) -> None:
    assert es_numero_o_vacio(texto)


def test_numero_no_finito_es_de_otro_tipo() -> None:
    assert not tipo_permitido(math.inf) and not tipo_permitido(-math.inf) and not tipo_permitido(math.nan)
    assert tipo_permitido(1e300)


def test_nan_en_mallas_salta_la_fila_con_aviso() -> None:
    mallas = [list(f) for f in MALLAS_MINIMA] + [["BBB2002", "nan", "", 2, "", "SI", "", "ICI", 0.5]]
    r = importar_xlsx(planilla_minima(MALLAS=mallas))
    aviso = next(a for a in r.informe.avisos if a.hoja == "MALLAS")
    assert (aviso.codigo, aviso.celda, aviso.texto) == ("tipo_invalido", "B3", "nan")
    assert [f[0] for f in r.datos.mallas[1:]] == ["AAA1001"]


# --- H3 (menor): la regla de la hoja de asignaturas es la de JS (\d ASCII, $ al final) ---

def test_hoja_asignaturas_con_digitos_no_ascii_o_salto_final() -> None:
    assert elegir_hoja_asignaturas(["Asignaturas２０２７-１"]) == ""
    assert elegir_hoja_asignaturas(["Asignaturas2027-1\n"]) == ""


def test_numero_no_finito_en_sala_o_est_salta_la_clase() -> None:
    from apoyo_importacion import grilla_minima
    grilla = grilla_minima({(3, 0): ["AAA1001-1", "CATEDRA", "", "S1", 20]})
    xlsx = _cambiar_parte(planilla_minima(HorariosYSalas=grilla), "xl/worksheets/sheet1.xml",
                          lambda x: re.sub(r'(<c r="H3"[^>]*>)<v>20</v>', r"\1<v>1e999</v>", x))
    r = importar_xlsx(xlsx)
    aviso = next(a for a in r.informe.avisos if a.celda == "H3")
    assert (aviso.nivel, aviso.codigo) == ("salto_clase", "tipo_invalido")
    assert r.datos.clases == []
