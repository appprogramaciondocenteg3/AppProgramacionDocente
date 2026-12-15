"""Componente G (test.gs): calcularProbAprobacion_ y calcularParalelos_, a mano y en vivo con Node.

Solo datos inventados: las constantes de test.gs no se leen. specs/importacion/SPEC.md, criterio 6.
"""

from __future__ import annotations

import json
import math
from typing import Any

import pytest

from app.importacion.aprobacion import aplicar_columna, calcular_paralelos, calcular_prob_aprobacion
from motor.azar import mulberry32

ENC_MALLAS = ["Clave", "prob_aprob", "Homologaciones", "Se Dicta Homologable?", "Carrera"]


def _igual(a: Any, b: Any) -> bool:
    """Igualdad con JSON: un float entero de Python (0.0) y su número de JS (0) son lo mismo."""
    return json.loads(json.dumps(a)) == b


def test_prob_aprobacion_a_mano() -> None:
    datos = [ENC_MALLAS,
             ["AAA1001", 0.8, "XAA1001", "", "ICI"],  # (0,5 + 0,705) / 2 = 0,6025 → 0,6
             ["BBB2002", "0,7", "", "YBB2002, BBB2002", "INF"],  # (0,9 + 0,6) / 2 = 0,75
             ["CCC3003", "", "", "", "ICI"],  # sin dato
             [" ", 0.3, "", "", ""],  # sin clave: queda igual
             ["DDD4004", 0.9, "", "", "ICI"]]  # 0,904 → 0,9: difiere en menos de 0,005, no es cambio
    aprob = {"AAA1001": [0.5, 2], "XAA1001": [0.705, 1], "BBB2002": [0.9, 1], "YBB2002": [0.6, 1],
             "DDD4004": [0.904, 1]}
    r = calcular_prob_aprobacion(datos, aprob)
    assert r["col"] == 1
    assert r["columna"] == [[0.6], [0.75], [""], [0.3], [0.9]]
    assert [(c["clave"], c["antes"], c["nuevo"], c["cursos"]) for c in r["cambios"]] == [
        ("AAA1001", 0.8, 0.6, ["AAA1001", "XAA1001"]), ("BBB2002", 0.7, 0.75, ["BBB2002", "YBB2002"])]
    assert r["sinDato"] == ["CCC3003"]


def test_prob_aprobacion_sin_columnas() -> None:
    with pytest.raises(ValueError, match="MALLAS necesita"):
        calcular_prob_aprobacion([["Clave", "prob_aprob"]], {})


def test_paralelos_a_mano() -> None:
    datos = [["Clave", "Nombre", "Paralelos  2026"], ["AAA1001", "x", 2], ["BBB2002", "y", ""],
             ["OII", "z", ""], ["CCC3003", "w", 1], ["", "", ""]]
    r = calcular_paralelos(datos, {"AAA1001": 2, "BBB2002": 3})
    assert r == {"col": 2, "titulo": "Paralelos 2026", "columna": [[2], [3], [""], [1], [""]], "conDato": 2,
                 "cambios": 1, "sinDato": ["CCC3003"]}
    aplicar_columna(datos, r["col"], r["columna"])
    assert [f[2] for f in datos[1:]] == [2, 3, "", 1, ""]


def test_paralelos_con_otro_anio() -> None:
    datos = [["Clave", "Paralelos 2027"], ["AAA1001", 1]]
    with pytest.raises(ValueError):
        calcular_paralelos(datos, {"AAA1001": 2})
    assert calcular_paralelos(datos, {"AAA1001": 2}, titulo=r"^PARALELOS \d{4}$")["columna"] == [[2]]


def test_prob_aprobacion_igual_que_node(legacy_test_gs: Any) -> None:
    datos = [ENC_MALLAS + ["Otra"],
             ["AAA1001", 0.8, "XAA1001", "", "ICI", 1],
             ["BBB2002", "0,7", "", "YBB2002, BBB2002", "INF", ""],
             ["CCC3003", "", "", "", "ICI", ""],
             ["", 0.3, "AAA1001", "", "", ""],
             ["DDD4004", 0.9, "", "", "", ""],
             ["EEE5005", "texto", " AAA1001 ,, XAA1001", "", "ICD", ""]]
    aprob = {"AAA1001": [0.5, 2], "XAA1001": [0.705, 1], "BBB2002": [0.9, 1], "YBB2002": [0.6, 1],
             "DDD4004": [0.904, 1]}
    assert _igual(calcular_prob_aprobacion(datos, aprob), legacy_test_gs("calcularProbAprobacion_", datos, aprob))


def test_prob_aprobacion_al_azar_igual_que_node(legacy_test_gs: Any) -> None:
    """60 MALLAS inventadas al azar (semilla fija) en un solo proceso de Node por caso."""
    azar = mulberry32(1313)
    siglas = [f"S{n:03d}" for n in range(12)]
    for _ in range(20):
        aprob = {s: [math.floor(azar() * 1000) / 1000, 1] for s in siglas if azar() < 0.6}
        datos = [ENC_MALLAS]
        for _ in range(8):
            def algunas() -> str:
                return ", ".join(s for s in siglas if azar() < 0.15)
            previo = [0.5, "0,25", "", "x", 0.333][math.floor(azar() * 5)]
            datos.append([siglas[math.floor(azar() * 12)] if azar() < 0.9 else "", previo, algunas(), algunas(), "ICI"])
        assert _igual(calcular_prob_aprobacion(datos, aprob), legacy_test_gs("calcularProbAprobacion_", datos, aprob))


def test_paralelos_igual_que_node(legacy_test_gs: Any) -> None:
    datos = [["Clave", "Nombre", " paralelos   2026 "], ["AAA1001", "x", 2], ["BBB2002", "y", ""],
             ["OII", "z", ""], ["CCC3003", "w", "1"], ["", "", ""], ["OII2", "", 4]]
    paralelos = {"AAA1001": 2, "BBB2002": 3, "CCC3003": 1}
    assert _igual(calcular_paralelos(datos, paralelos), legacy_test_gs("calcularParalelos_", datos, paralelos))
    sin_columna = [["Clave"], ["AAA1001"]]
    with pytest.raises(ValueError) as e:
        calcular_paralelos(sin_columna, paralelos)
    assert str(e.value) == legacy_test_gs("calcularParalelos_", sin_columna, paralelos)["error"]
