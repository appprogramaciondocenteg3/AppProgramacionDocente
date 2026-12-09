"""Paridad de movimientos, sugerencias y reparto tras mover (R-MOV-01 a R-MOV-10, G-09 a G-11)."""

from typing import Any

import pytest

from motor.dominio.cambios import MovimientoInvalido, mover_clase
from motor.dominio.config import Config
from motor.dominio.fotografia import codificar
from motor.dominio.modelo import DatosSemestre
from motor.dominio.movimientos import aplicar_movimiento, mejor_destino, sugerencias
from motor.dominio.normalizacion import normalizar_paralelo
from motor.dominio.semana import id_bloque
from motor.dominio.simulacion import Simulacion, alumnos_que_cambian, simular
from tests.escenario_neutro import datos_y_config
from tests.paridad import como_js, escenario, esperados
from tests.test_catalogo import _comparar

ESC_B = escenario("escenario-prueba-B")
ESPERADO = esperados("escenario-B")
REPLICA = next(v for v in esperados("variantes-B")["variantes"] if v["nombre"] == "replica")


def _simulacion_b(mejora_local: bool = True) -> tuple[DatosSemestre, Config, Simulacion]:
    datos, config = datos_y_config(ESC_B, mejora_local)
    return datos, config, simular(datos, config)


def _sin_conflictos(resumen: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in resumen.items() if k != "conflictos"}


def test_paridad_movimientos_con_reubicacion() -> None:
    _, _, sim = _simulacion_b()
    assert len(ESPERADO["movimientos"]) == 430
    for caso in ESPERADO["movimientos"]:
        r = aplicar_movimiento(sim.estado, sim.contexto, caso["paralelo"], caso["desde"], caso["hasta"], True)
        assert como_js(r.estado) == caso["estado"], caso["resumen"]
        assert como_js(r.reubicaciones) == caso["reubicaciones"], caso["resumen"]
        assert _sin_conflictos(como_js(r.resumen)) == caso["resumen"]


@pytest.mark.parametrize("caso", ESPERADO["sugerencias"],
                         ids=[f"{c['paralelo']}@{c['desde']}-{'reubicar' if c['reubicar'] else 'fijo'}"
                              for c in ESPERADO["sugerencias"]])
def test_paridad_sugerencias(caso: dict[str, Any]) -> None:
    _, _, sim = _simulacion_b()
    obtenidas = sugerencias(sim.estado, sim.contexto, caso["paralelo"], caso["desde"], 35, caso["reubicar"])
    assert como_js(obtenidas) == caso["lista"]


@pytest.mark.parametrize("golden", ["G-09", "G-10"])
def test_g09_g10_primeras_sugerencias_del_handoff(golden: str) -> None:
    g = ESC_B["esperados_handoff"][golden]
    _, _, sim = _simulacion_b(g["mejoraLocal"])
    obtenidas = como_js(sugerencias(sim.estado, sim.contexto, g["paralelo"], g["bloqueDesde"], 35, g["reubicar"]))
    for esperada, obtenida in zip(g["primeras"], obtenidas, strict=False):
        assert {k: obtenida[k] for k in esperada} == esperada


def test_paridad_reparto_tras_mover() -> None:
    """Mover y repartir de nuevo a todos (R-MOV-09, supuesto de V-08) da lo mismo que el código antiguo."""
    datos, config, antes = _simulacion_b()
    esperado = ESPERADO["repartoTrasMover"]
    m = esperado["movimiento"]
    paralelo = normalizar_paralelo(m["paralelo"])
    desde, hasta = id_bloque(m["desde"]), id_bloque(m["hasta"])
    assert paralelo is not None and desde is not None and hasta is not None
    movida = mover_clase(datos, config, paralelo, desde, m["sala"], hasta, m["sala"])
    despues = simular(movida.datos, config)

    _comparar(despues.catalogo, esperado["catalogo"])
    assert despues.fotografia.alumnos == esperado["fotografia"]
    assert codificar(despues.fotografia.alumnos) == esperado["pf1"]
    assert como_js(despues.estado) == esperado["estado"]
    assert como_js(despues.resumen) == esperado["resumen"]
    assert como_js(despues.razones) == esperado["razones"]
    assert alumnos_que_cambian(antes.fotografia.alumnos, despues.fotografia.alumnos) == esperado["alumnosQueCambian"]


def test_g11_del_handoff() -> None:
    datos, config, antes = _simulacion_b()
    g = ESC_B["esperados_handoff"]["G-11"]
    despues = simular(mover_clase(datos, config, "CCC3003-01", 1, "S3", 14, "S3").datos, config)
    assert despues.resumen.alumnos_con_choque == g["conMejora"]["alumnosConChoque"]
    assert despues.resumen.choques == g["conMejora"]["choques"]
    assert despues.resumen.desbalance == g["conMejora"]["desbalance"]
    assert str(despues.resumen.ventanas_por_alumno).startswith(g["conMejora"]["ventanasPorAlumno"]["aprox"])
    assert str(despues.razones.fo_total).startswith(g["conMejora"]["foTotal"]["aprox"])
    assert despues.resumen.alumnos_con_choque - antes.resumen.alumnos_con_choque == g["deltaAlumnosConChoqueContraG06"]


def test_mejor_destino_no_tiene_conflictos_y_mejora() -> None:
    _, _, sim = _simulacion_b()
    mejor = mejor_destino(sim.estado, sim.contexto, "CCC3003-01", reubicar=True)
    assert mejor is not None and not mejor.conflictos and mejor.delta_alumnos_con_choque < 0
    assert mejor_destino(sim.estado, sim.contexto, "MAT1000-XX") is None  # externo: no se sugiere moverlo


# --- Validaciones duras de R-MOV-10 y réplica de R-MOV-08 --------------------------------------


@pytest.mark.parametrize(("args", "mensaje"), [
    (("CCC3003-01", 1, "S9", 14, "S3"), "Esa columna no es de una sala."),
    (("CCC3003-01", 1, "S1", 14, "S3"), "La hoja cambió desde el análisis: vuelve a seleccionar CCC3003-01."),
    (("CCC3003-01", 1, "S3", 40, "S3"), "No encontré el bloque de destino en la hoja."),
    (("CCC3003-01", 1, "S3", 14, "S9"), "La sala de destino no es válida."),
    (("CCC3003-01", 1, "S3", 1, "S3"), "Esa sala se ocupó en Lu 3 - 4 mientras elegías. Elige otra."),
])
def test_validaciones_de_mover(args: tuple[str, int, str, int, str], mensaje: str) -> None:
    datos, config = datos_y_config(ESC_B)
    with pytest.raises(MovimientoInvalido) as error:
        mover_clase(datos, config, *args)
    assert str(error.value) == mensaje


def test_no_se_mueve_a_un_bloque_donde_ya_tiene_clase() -> None:
    datos, config = datos_y_config(ESC_B)
    cat = simular(datos, config).catalogo
    p = next(p for p, bs in cat.bloques_por_paralelo.items() if len(bs) > 1)
    desde, otro = cat.bloques_por_paralelo[p][:2]
    entrada = next(e for e in cat.entradas if e.paralelo == p and e.bloque == desde)
    libre = next(s.nombre for s in datos.salas
                 if not any(c.sala == s.nombre and id_bloque(c.bloque) == otro for c in datos.clases))
    with pytest.raises(MovimientoInvalido, match=f"{p} ya tiene clases en"):
        mover_clase(datos, config, p, desde, entrada.sala_columna, otro, libre)


def test_replica_acompana_si_va_a_su_misma_sala_real() -> None:
    datos, config = datos_y_config(REPLICA["escenario"])
    with pytest.raises(MovimientoInvalido, match="réplica de otra"):
        mover_clase(datos, config, "CCC3003-01", 1, "S3", 14, "S3-B")
    movida = mover_clase(datos, config, "CCC3003-01", 1, "S3-B", 14, "S3")  # elegida desde la réplica
    assert movida.nota_replica == " + su réplica"
    en_mi12 = {c.sala for c in movida.datos.clases if c.bloque == "Mi 1 - 2"}
    assert {"S3", "S3-B"} <= en_mi12
    assert not any(c.bloque == "Lu 3 - 4" and c.sala in ("S3", "S3-B") for c in movida.datos.clases)


def test_replica_se_quita_si_va_a_otra_sala() -> None:
    datos, config = datos_y_config(REPLICA["escenario"])
    libre = next(s.nombre for s in datos.salas if s.nombre in ("S1", "S2")
                 and not any(c.sala == s.nombre and c.bloque == "Mi 1 - 2" for c in datos.clases))
    movida = mover_clase(datos, config, "CCC3003-01", 1, "S3", 14, libre)
    assert movida.nota_replica == " · se quita su réplica"
    assert not any(c.sala == "S3-B" and normalizar_paralelo(c.paralelo) == "CCC3003-01" for c in movida.datos.clases)


def test_la_marca_a3_viaja_con_la_clase() -> None:
    datos, config = datos_y_config(REPLICA["escenario"])
    movida = mover_clase(datos, config, "EEE5005-02", id_bloque("Mi 11 - 12") or 0, "S2", 34, "S2")
    clase = next(c for c in movida.datos.clases if c.bloque == "Vi 13 - 14" and c.sala == "S2")
    assert clase.pide_a3 and clase.est == 12 and clase.actividad.strip().upper() == "TALLER"
