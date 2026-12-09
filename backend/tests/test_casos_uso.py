"""Casos de uso de un escenario, con el repositorio en memoria y una fuente de datos falsa."""

from dataclasses import dataclass

import pytest

from app.contenedor import Contenedor
from motor.aplicacion.errores import ClaseNoEncontrada, ConflictoDeVersion, EscenarioNoEncontrado
from motor.aplicacion.escenario import Escenario
from motor.aplicacion.puertos.archivos import LecturaSemestre, Problema
from motor.dominio.cambios import MovimientoInvalido
from motor.dominio.modelo import DatosSemestre
from tests.escenario_neutro import datos_y_config
from tests.paridad import como_js, escenario, esperados

ESC_B = escenario("escenario-prueba-B")


@dataclass
class FuenteFalsa:
    lectura: LecturaSemestre

    def leer(self) -> LecturaSemestre:
        return self.lectura


@dataclass
class FormatoFalso:
    extension: str = "txt"
    tipo_mime: str = "text/plain"

    def escribir(self, datos: DatosSemestre) -> bytes:
        return f"{len(datos.clases)} clases".encode()


def _importado() -> tuple[Contenedor, Escenario]:
    contenedor = Contenedor.en_memoria()
    datos, config = datos_y_config(ESC_B)
    aviso = Problema("clases.csv", 7, "actividad", "Actividad desconocida", "avisa")
    resultado = contenedor.importar_datos.ejecutar(FuenteFalsa(LecturaSemestre(datos, [aviso])), config)
    assert resultado.escenario is not None
    assert resultado.informe == [aviso]
    return contenedor, resultado.escenario


def test_importar_crea_el_escenario_con_la_fotografia_del_codigo_antiguo() -> None:
    contenedor, e = _importado()
    assert e.version == 1 and contenedor.lector.cantidad() == 1
    assert como_js(e.simulacion.resumen) == esperados("escenario-B")["conMejoraLocal"]["resumen"]


def test_importar_con_un_problema_que_bloquea_no_crea_nada() -> None:
    contenedor = Contenedor.en_memoria()
    datos, config = datos_y_config(ESC_B)
    error = Problema("salas.csv", 3, "capacidad", "No es un número", "bloquea")
    resultado = contenedor.importar_datos.ejecutar(FuenteFalsa(LecturaSemestre(datos, [error])), config)
    assert resultado.escenario is None and resultado.informe == [error]
    assert contenedor.lector.cantidad() == 0


def test_consultar_un_escenario_que_no_existe() -> None:
    with pytest.raises(EscenarioNoEncontrado):
        Contenedor.en_memoria().consultar_escenario.ejecutar("no-existe")


def test_evaluar_da_deltas_avisos_y_salas() -> None:
    contenedor, e = _importado()
    ev = contenedor.evaluar_movimiento.ejecutar(e.id, "CCC3003-01", 1, 7)
    assert ev.resumen.delta_alumnos_con_choque == -1
    assert ev.resumen.conflictos == ["EVA no está disponible en ese bloque"]
    assert ev.estudiantes == 20
    cabe = [s.cabe for s in ev.salas if not s.misma]
    assert cabe == sorted(cabe, reverse=True)  # las que caben van antes que las que no
    with pytest.raises(ClaseNoEncontrada):
        contenedor.evaluar_movimiento.ejecutar(e.id, "CCC3003-01", 2, 7)


def test_sugerir_es_lo_mismo_que_el_codigo_antiguo_y_nada_para_los_externos() -> None:
    contenedor, e = _importado()
    caso = next(c for c in esperados("escenario-B")["sugerencias"] if c["paralelo"] == "CCC3003-01" and c["reubicar"])
    assert como_js(contenedor.sugerir_destinos.ejecutar(e.id, "CCC3003-01", caso["desde"])) == caso["lista"]
    externo = next(p for p in e.simulacion.catalogo.paralelos if p.endswith("-XX"))
    bloque = e.simulacion.catalogo.bloques_por_paralelo[externo][0]
    assert contenedor.sugerir_destinos.ejecutar(e.id, externo, bloque) == []


def test_aplicar_reparte_de_nuevo_y_sube_la_version() -> None:
    contenedor, e = _importado()
    r = contenedor.aplicar_movimiento.ejecutar(e.id, 1, "CCC3003-1", 1, 14, "S3")
    esperado = esperados("escenario-B")["repartoTrasMover"]
    assert r.escenario.version == 2
    assert r.alumnos_que_cambian == esperado["alumnosQueCambian"]
    assert como_js(r.escenario.simulacion.resumen) == esperado["resumen"]
    assert r.delta_alumnos_con_choque == -1
    assert contenedor.consultar_escenario.ejecutar(e.id) == r.escenario


def test_aplicar_con_version_vieja_da_conflicto_y_no_cambia_nada() -> None:
    contenedor, e = _importado()
    contenedor.aplicar_movimiento.ejecutar(e.id, 1, "CCC3003-01", 1, 14, "S3")
    vigente = contenedor.consultar_escenario.ejecutar(e.id)
    with pytest.raises(ConflictoDeVersion):
        contenedor.aplicar_movimiento.ejecutar(e.id, 1, "AAA1001-01", 0, 20, "S1")
    assert contenedor.consultar_escenario.ejecutar(e.id) == vigente


def test_aplicar_con_una_validacion_que_falla_no_cambia_nada() -> None:
    contenedor, e = _importado()
    with pytest.raises(MovimientoInvalido):
        contenedor.aplicar_movimiento.ejecutar(e.id, 1, "CCC3003-01", 1, 14, "S9")
    assert contenedor.consultar_escenario.ejecutar(e.id).version == 1


def test_exportar_usa_el_formato_dado() -> None:
    contenedor, e = _importado()
    archivo = contenedor.exportar.ejecutar(e.id, FormatoFalso())
    assert (archivo.nombre, archivo.tipo_mime, archivo.contenido) == ("horario-v1.txt", "text/plain", b"13 clases")
