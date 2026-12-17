"""Profesor por actividad (V-10, Sesión RC5): casos calculados a mano en specs/profesor-actividad/SPEC.md.

Datos inventados. La grilla ``_grilla()`` es la del SPEC («Casos a mano»).
"""

from __future__ import annotations

import copy
from typing import Any

import pytest

from apoyo import json_js, pf_fixture
from apoyo_importacion import grilla_minima
from motor.cambios import (ProfesorBloqueado, contexto_de_trabajo, corregir_profesor, deshacer, trabajo_inicial,
                           validar_mover)
from motor.catalogo import construir_catalogo, normalizacion_de
from motor.config import config_por_defecto
from motor.profesor_actividad import casos_dudosos, profesores_por_actividad, tabla_desde_hoja
from motor.recursos import conflictos, construir_recursos, profesor_del_paralelo

PREDICCION = [["rut", "asignaturas"], [1, "AAA1001, BBB2002"], [2, "CCC3003, DDD4004"]]
HOJA = [{"paralelo": "BBB2002-01", "actividad": "LABORATORIO", "profesor": "DIEGO", "celda": "A2"},
        {"paralelo": "CCC3003-01", "actividad": "CATEDRA", "profesor": "ELISA", "celda": "A3"},
        {"paralelo": "CCC3003-01", "actividad": "CATEDRA", "profesor": " felipe ", "celda": "A4"},
        {"paralelo": "DDD4004-01", "actividad": "TALLER", "profesor": "HUGO", "celda": "A5"}]


def _grilla() -> list[list[Any]]:
    """Fila de la hoja = 3 + id del bloque (Lu 1-2 es la 3); sala 0 es S1 y 1 es S2."""
    return grilla_minima({
        (3, 0): ["AAA1001-1", "CATEDRA", "ANA, BETO"], (4, 0): ["AAA1001-1", "TALLER", "ANA, BETO"],
        (5, 0): ["AAA1001-1", "LABORATORIO", "ANA, BETO"],
        (3, 1): ["BBB2002-1", "CATEDRA", "CARLA, DIEGO"], (10, 0): ["BBB2002-1", "LABORATORIO", "CARLA, DIEGO"],
        (4, 1): ["CCC3003-1", "CATEDRA", "ELISA, FELIPE, GABRIEL"],
        (6, 0): ["DDD4004-1", "CATEDRA", "HUGO"], (7, 0): ["DDD4004-1", "CATEDRA", "IRENE"],
        (8, 0): ["EEE5005-1", "AYUDANTIA", "ANA"]})


def _d(*nombres: str, origen: str = "deducida") -> dict[str, Any]:
    return {"profesores": list(nombres), "origen": origen}


@pytest.fixture
def cat() -> dict[str, Any]:
    return construir_catalogo(_grilla(), config_por_defecto())


@pytest.fixture
def tabla(cat: dict[str, Any]) -> dict[str, Any]:
    return tabla_desde_hoja(HOJA, normalizacion_de(cat))


def test_sin_tabla_todo_es_deducido_con_la_regla_antigua(cat):
    assert json_js(profesores_por_actividad(cat)) == json_js({
        "AAA1001-01": {"CATEDRA": _d("ANA"), "TALLER": _d("BETO"), "LABORATORIO": _d("ANA")},
        "BBB2002-01": {"CATEDRA": _d("CARLA", "DIEGO"), "LABORATORIO": _d("CARLA", "DIEGO")},
        "CCC3003-01": {"CATEDRA": _d("ELISA", "FELIPE", "GABRIEL")},
        "DDD4004-01": {"CATEDRA": _d("HUGO", "IRENE")},
    })  # EEE5005-01 solo tiene ayudantía: no ata al profesor (R-PRO-01)


def test_casos_dudosos_sin_tabla(cat):
    assert [(c["codigo"], c["paralelo"], c.get("actividad"), c.get("nombres")) for c in casos_dudosos(cat)] == [
        ("varios_sin_taller", "BBB2002-01", None, ["CARLA", "DIEGO"]),
        ("mas_de_dos_nombres", "CCC3003-01", None, ["ELISA", "FELIPE", "GABRIEL"]),
        ("textos_distintos", "DDD4004-01", "CATEDRA", None),
    ]


def test_la_hoja_manda_por_actividad(cat, tabla):
    assert tabla == {"BBB2002-01": {"LABORATORIO": _d("DIEGO", origen="hoja")},
                     "CCC3003-01": {"CATEDRA": _d("ELISA", "felipe", origen="hoja")},
                     "DDD4004-01": {"TALLER": _d("HUGO", origen="hoja")}}
    a = profesores_por_actividad(cat, None, tabla)
    assert a["BBB2002-01"] == {"CATEDRA": _d("CARLA", "DIEGO"), "LABORATORIO": _d("DIEGO", origen="hoja")}
    assert a["CCC3003-01"] == {"CATEDRA": _d("ELISA", "felipe", origen="hoja")}
    assert list(a["DDD4004-01"]) == ["CATEDRA", "TALLER"]
    assert [(c["codigo"], c["paralelo"], c.get("actividad")) for c in casos_dudosos(cat, None, tabla)] == [
        ("varios_sin_taller", "BBB2002-01", None),  # la cátedra sigue deducida
        ("textos_distintos", "DDD4004-01", "CATEDRA"),
        ("tabla_sin_clases", "DDD4004-01", "TALLER"),
    ]  # CCC3003-01 ya no es dudoso: la hoja trae su única actividad


def test_construir_recursos_con_la_tabla(cat, tabla):
    g = _grilla()
    sin = construir_recursos(g, cat)
    con = construir_recursos(g, cat, None, tabla)
    assert sin["profesorEnBloque"]["7|CARLA"] == ["BBB2002-01"] and "7|CARLA" not in con["profesorEnBloque"]
    assert con["profesorEnBloque"]["7|DIEGO"] == ["BBB2002-01"]
    assert "1|GABRIEL" in sin["profesorEnBloque"] and "1|GABRIEL" not in con["profesorEnBloque"]
    assert con["profesorEnBloque"]["1|FELIPE"] == ["CCC3003-01"]  # la clave va en mayúsculas, como antes
    assert profesor_del_paralelo(con, "BBB2002-01")["porActividad"] == {"CATEDRA": ["CARLA", "DIEGO"],
                                                                        "LABORATORIO": ["DIEGO"]}
    # Solo cambian las clases que nombra la tabla; lo demás, igual que sin ella
    for clave in ("disponibilidad", "siglaPorNombre", "nombrePorSigla", "conTaller", "tieneDisponibilidad"):
        assert json_js(con[clave]) == json_js(sin[clave])
    assert json_js(con["entradasPorParalelo"]["AAA1001-01"]) == json_js(sin["entradasPorParalelo"]["AAA1001-01"])


@pytest.mark.parametrize("tabla_vacia", [None, {}])
def test_sin_tabla_construir_recursos_es_el_original(tabla_vacia):
    fx = pf_fixture()
    cat = construir_catalogo(fx, config_por_defecto())
    assert json_js(construir_recursos(fx, cat, None, tabla_vacia)) == json_js(construir_recursos(fx, cat))


def test_la_tabla_usa_el_modo_del_catalogo():
    cfg = dict(config_por_defecto(), modoNormalizacion="v09")
    g = grilla_minima({(3, 0): ["AAA1001-1", "CATEDRA", "ANA"]})
    cat = construir_catalogo(g, cfg)
    t = tabla_desde_hoja([{"paralelo": "AAA1001-01", "actividad": "catedra", "profesor": "BETO"},
                          {"paralelo": "FIN100-1401", "actividad": "CATEDRA", "profesor": "EVA"}],  # inválido en v09
                         normalizacion_de(cat))
    assert t == {"AAA1001-01": {"CATEDRA": _d("BETO", origen="hoja")}}
    assert profesor_del_paralelo(construir_recursos(g, cat, None, t), "AAA1001-01")["profesores"] == ["BETO"]


# --- corregir como Cambio ---

@pytest.fixture
def trabajo(tabla) -> dict[str, Any]:
    t = trabajo_inicial(_grilla(), PREDICCION, config_por_defecto(), 1, False)
    t["profesoresPorActividad"] = tabla
    return t


def test_corregir_y_deshacer(trabajo, tabla):
    cfg = config_por_defecto()
    antes = copy.deepcopy(trabajo)
    t = corregir_profesor(trabajo, cfg, "BBB2002-01", "catedra", [" CARLA ", "carla"])
    assert trabajo == antes  # no muta
    assert t["pendientes"] == [{"tipo": "profesor", "paralelo": "BBB2002-01", "actividad": "CATEDRA",
                                "profesores": ["CARLA"], "antes": ["CARLA", "DIEGO"], "origenAntes": "deducida",
                                "texto": "BBB2002-01, cátedra: CARLA, DIEGO → CARLA"}]
    assert t["grilla"] is trabajo["grilla"]  # la corrección no toca la grilla
    assert t["profesoresPorActividad"]["BBB2002-01"] == {"CATEDRA": _d("CARLA", origen="editada"),
                                                          "LABORATORIO": _d("DIEGO", origen="hoja")}
    rec = contexto_de_trabajo(t, cfg)["recursos"]
    assert profesor_del_paralelo(rec, "BBB2002-01")["porActividad"] == {"CATEDRA": ["CARLA"],
                                                                        "LABORATORIO": ["DIEGO"]}
    assert "0|DIEGO" not in rec["profesorEnBloque"]
    d = deshacer(t)
    assert d["profesoresPorActividad"] == tabla and d["pendientes"] == [] and d["pila"] == []
    assert d["grilla"] == trabajo["grilla"] and d["estado"] == trabajo["estado"]


def test_deshacer_sin_tabla_previa_la_quita():
    cfg = config_por_defecto()
    t0 = trabajo_inicial(_grilla(), PREDICCION, cfg, 1, False)
    t = corregir_profesor(t0, cfg, "AAA1001-01", "TALLER", ["IRENE"])
    assert t["pendientes"][0]["texto"] == "AAA1001-01, taller: BETO → IRENE"
    assert "profesoresPorActividad" not in deshacer(t)


def test_quitar_el_profesor(trabajo):
    cfg = config_por_defecto()
    t = corregir_profesor(trabajo, cfg, "BBB2002-01", "CATEDRA", [])
    assert t["pendientes"][-1]["texto"] == "BBB2002-01, cátedra: CARLA, DIEGO → sin profesor"
    p = profesor_del_paralelo(contexto_de_trabajo(t, cfg)["recursos"], "BBB2002-01")
    assert p == {"profesores": ["DIEGO"], "sinProfesor": True, "porActividad": {"LABORATORIO": ["DIEGO"]}}


def test_dos_clases_a_la_vez_no_se_aplica(trabajo):
    cfg = config_por_defecto()
    with pytest.raises(ProfesorBloqueado) as e:  # ANA ya hace AAA1001-01 en Lu 1-2 (bloque 0)
        corregir_profesor(trabajo, cfg, "BBB2002-01", "CATEDRA", ["CARLA", "ana"])
    assert str(e.value) == "ana ya hace clases en Lu 1 - 2 (AAA1001-01): no puede tener dos clases a la vez."
    assert (e.value.codigo, e.value.profesor, e.value.bloque, e.value.paralelos) == ("ocupado", "ana", 0, ["AAA1001-01"])
    # el laboratorio de BBB2002-01 es en Ma 1-2 (bloque 7): ahí ANA está libre
    t = corregir_profesor(trabajo, cfg, "BBB2002-01", "LABORATORIO", ["ANA"])
    assert t["profesoresPorActividad"]["BBB2002-01"]["LABORATORIO"] == _d("ANA", origen="editada")


def test_la_correccion_cuenta_al_mover_en_v07(trabajo):
    cfg = config_por_defecto()
    g = trabajo["grilla"]
    mover = {"paralelo": "DDD4004-01", "fila": 6, "columna": 4, "destino": 2, "columnaDestino": 9}  # a Lu 5-6, S2
    rec = contexto_de_trabajo(trabajo, cfg)["recursos"]
    assert "error" not in validar_mover(g, cfg, rec, mover, modo="v07")  # HUGO está libre en Lu 5-6
    t = corregir_profesor(trabajo, cfg, "DDD4004-01", "CATEDRA", ["ANA"])  # ANA libre en Mi 1-2 y Ju 1-2
    rec = contexto_de_trabajo(t, cfg)["recursos"]
    assert validar_mover(g, cfg, rec, mover, modo="v07") == {"error": "ANA ya hace clases ahí (AAA1001-01)",
                                                             "codigo": "ocupado"}
    assert conflictos(rec, "DDD4004-01", 3, 2) == ["ANA ya hace clases ahí (AAA1001-01)"]


def test_mismos_profesores_no_cambia_nada(trabajo):
    cfg = config_por_defecto()
    assert corregir_profesor(trabajo, cfg, "AAA1001-01", "TALLER", ["BETO"]) == trabajo
    assert corregir_profesor(trabajo, cfg, "BBB2002-01", "LABORATORIO", ["DIEGO"]) == trabajo


@pytest.mark.parametrize(("paralelo", "actividad", "nombres", "mensaje"), [
    ("EEE5005-01", "AYUDANTIA", ["ANA"], "no ata al profesor"),
    ("EEE5005-01", "CATEDRA", ["ANA"], "no tiene clases de cátedra"),
    ("DDD4004-01", "TALLER", ["HUGO"], "no tiene clases de taller"),  # está en la tabla, pero sin clases
    ("AAA1001-01", "CATEDRA", ["ANA, BETO"], "no puede llevar coma"),
])
def test_correcciones_que_no_se_aceptan(trabajo, paralelo, actividad, nombres, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        corregir_profesor(trabajo, config_por_defecto(), paralelo, actividad, nombres)
