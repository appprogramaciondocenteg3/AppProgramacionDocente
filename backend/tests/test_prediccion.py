"""Paridad de la predicción (Sesión 14a) con G-13…G-17 (Prediccion.gs sobre fixtures/prediccion-a).

Los esperados vienen de ``tools/paridad/esperados-prediccion.js``, que serializa con orden
explícito: un Map o un objeto de JS es ``{"$obj": [[clave, valor]…]}`` y un Set es una
lista. Aquí se serializa lo mismo desde Python y se compara con igualdad estricta
(un bool nunca es igual a un número).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from apoyo_prediccion import afirmar_igual, igual, ser, ser_fila, ser_lectura
from motor.azar import mulberry32
from motor.prediccion import (
    cargar_parametros,
    carrera_de,
    contar_max_real,
    cursando_en_malla,
    editables,
    leer_alumnos,
    leer_mallas,
    pares_incompatibles,
    preparar_incompatibles,
    simular_replica,
)

RAIZ = Path(__file__).resolve().parents[2]
FIXTURE = RAIZ / "fixtures" / "prediccion-a"


def _leer(nombre: str) -> Any:
    with (FIXTURE / nombre).open(encoding="utf-8") as f:
        return json.load(f)


MALLAS = _leer("mallas.json")
ALUMNOS = _leer("alumnos.json")
HORARIO = _leer("horario.json")


def preparado(guardados: Any) -> dict[str, Any]:
    """Lo mismo que ``preparado`` de esperados-prediccion.js: parámetros, lectura, incompatibles."""
    par = cargar_parametros(guardados)
    lec = leer_mallas(MALLAS, par)
    alu = leer_alumnos(ALUMNOS, lec["mallas"])
    return {"par": par, "lec": lec, "alu": alu, "inc": preparar_incompatibles(HORARIO),
            "rnd": mulberry32(par["SEMILLA"]), "ausentes": {}}


def replica(e: dict[str, Any]) -> dict[str, Any]:
    filas, carreras = simular_replica(e["alu"]["alumnos"], e["lec"], e["par"], e["inc"], e["rnd"], e["ausentes"])
    return {
        "filas": [ser_fila(f) for f in filas],
        "carrerasFila": carreras,
        "ausentes": ser(e["ausentes"]),
        "saltados": ser(e["inc"].saltados),
        "niveles": ser([a.get("nivel") for a in e["alu"]["alumnos"]]),
    }


def _json_o_vacio(texto: str | None) -> Any:
    """Lo que hace el ``try`` de cargarParametrosGuardados_ antes de leer (lo hará la API)."""
    try:
        return json.loads(texto or "{}")
    except ValueError:
        return {}


def test_g13_parametros_y_generador(esperado):
    e = esperado("G-13")
    obtenidos = [ser(editables(cargar_parametros(_json_o_vacio(t)))) for t in e["entradas"]["guardados"]]
    afirmar_igual(obtenidos, e["resultado"]["parametros"])
    g = mulberry32(12345)
    assert [g(), g(), g()] == e["resultado"]["mulberry32"]


def test_g14_lectura_y_carreras(esperado):
    e = esperado("G-14")
    p = preparado({})
    afirmar_igual(ser_lectura(p["lec"]), e["resultado"]["mallas"])
    afirmar_igual(ser(p["alu"]), e["resultado"]["alumnos"])
    afirmar_igual([carrera_de(n, pl) for n, pl in e["entradas"]["carreraDe"]], e["resultado"]["carreraDe"])


def test_g15_incompatibles_y_max_real(esperado):
    e = esperado("G-15")
    r = e["resultado"]
    afirmar_igual(ser(pares_incompatibles(HORARIO, True)), r["soloServicio"])
    afirmar_igual(ser(pares_incompatibles(HORARIO, False)), r["todos"])
    inc = preparar_incompatibles(HORARIO, extra=e["entradas"]["extra"])
    afirmar_igual(ser({"mapa": {k: list(v) for k, v in inc.mapa.items()}, "pares": inc.pares}), r["conExtra"])
    p = preparado({})
    afirmar_igual(ser(contar_max_real(p["lec"]["mallas"], p["lec"]["homolMap"], p["alu"]["alumnos"])), r["maxReal"])
    afirmar_igual([list(cursando_en_malla(a, p["lec"]["homolMap"])) for a in p["alu"]["alumnos"]],
                  r["cursandoEnMalla"])


def test_g16_una_replica(esperado):
    afirmar_igual(replica(preparado({})), esperado("G-16")["resultado"])


def test_g17_dos_replicas_con_otros_parametros(esperado):
    e = esperado("G-17")
    p = preparado(json.loads(e["entradas"]["guardados"]))
    primera = replica(p)
    segunda = replica(p)
    afirmar_igual(primera, e["resultado"]["primera"])
    afirmar_igual(segunda, e["resultado"]["segunda"])


def test_v20_el_sufijo_es_un_indice(esperado):
    """V-20: a quien le faltan 4 optativos (y le caben) se le agregan _0…_3 (índices, no cantidad)."""
    filas = esperado("G-16")["resultado"]["filas"]
    alumnos = leer_alumnos(ALUMNOS, leer_mallas(MALLAS, cargar_parametros({}))["mallas"])["alumnos"]
    x12 = alumnos[10]
    assert x12["optativos"] == 4 and x12["noAprobadas"] == ["ICI6100"]
    assert filas[10]["siglas"] == ["OPT_4CR_0", "OPT_4CR_1", "OPT_4CR_2", "OPT_4CR_3"]
    lec = leer_mallas(MALLAS, cargar_parametros({}))
    assert [k for k in lec["mallas"]["ICI"] if k.startswith("OPT_")] == [f"OPT_4CR_{i}" for i in range(4)]


def test_parametros_none_falla_como_js():
    with pytest.raises(TypeError):
        cargar_parametros(None)
