"""Paridad del estado, el resumen y las razones de la FO (G-06, G-07, R-MET)."""

import pytest

from motor.dominio.catalogo import construir_catalogo, cursos_por_alumno
from motor.dominio.fotografia import construir_fotografia, ocupacion_completa
from motor.dominio.metricas import distribucion, estado_desde_fotografia, razones
from motor.dominio.resumen import armar_resumen
from tests.escenario_neutro import datos_y_config
from tests.paridad import como_js, escenario, esperados

ESC_B = escenario("escenario-prueba-B")


@pytest.mark.parametrize(("clave", "mejora_local"), [("conMejoraLocal", True), ("sinMejoraLocal", False)])
def test_paridad_estado_resumen_y_razones(clave: str, mejora_local: bool) -> None:
    esperado = esperados("escenario-B")[clave]
    datos, config = datos_y_config(ESC_B, mejora_local)
    cat = construir_catalogo(datos, config)
    foto = construir_fotografia(cursos_por_alumno(datos.prediccion, cat, config), cat, config)
    ocupacion = ocupacion_completa(cat, foto.alumnos)
    estado = estado_desde_fotografia(foto.alumnos, cat.bloques_por_paralelo, config.ventana_ideal)

    assert como_js(estado) == esperado["estado"]
    assert como_js(armar_resumen(cat, ocupacion, estado, config.replicas, mejora_local, 8, foto.alumnos)) \
        == esperado["resumen"]
    assert como_js(razones(cat, ocupacion, estado, config)) == esperado["razones"]


@pytest.mark.parametrize(("golden", "mejora_local"), [("G-06", True), ("G-07", False)])
def test_alumnos_con_choque_del_handoff(golden: str, mejora_local: bool) -> None:
    """La cifra principal de G-06 y G-07, leída directamente de la tabla del HANDOFF."""
    datos, config = datos_y_config(ESC_B, mejora_local)
    cat = construir_catalogo(datos, config)
    foto = construir_fotografia(cursos_por_alumno(datos.prediccion, cat, config), cat, config)
    estado = estado_desde_fotografia(foto.alumnos, cat.bloques_por_paralelo, config.ventana_ideal)
    resumen = armar_resumen(cat, ocupacion_completa(cat, foto.alumnos), estado, config.replicas, mejora_local)
    handoff = ESC_B["esperados_handoff"][golden]
    assert resumen.alumnos_con_choque == handoff["resumen"]["alumnosConChoque"]
    assert estado.tot_ventana_cruda == handoff["estado"]["totVentanaCruda"]


def test_distribucion_acumulada() -> None:
    filas = distribucion({3: 1, 0: 2, 7: 1}, 4)
    assert [(f.valor, f.alumnos, f.acumulado, f.porcentaje) for f in filas] == [
        (0, 2, 2, 50.0), (3, 1, 3, 75.0), (7, 1, 4, 100.0)]
