"""Predicción: comparación diferencial en vivo con Prediccion.gs (Sesión 14a).

Escenarios inventados al azar (con ``mulberry32``, repetibles) con las rarezas que el
fixture no cubre: semestres negativos, decimales o «Infinity», créditos y
probabilidades como texto, ``opt_faltantes`` decimal o negativo, carreras numéricas,
alternativas HOM inexistentes, parámetros guardados raros (``null``, texto) y
semillas fuera de rango. Cada escenario corre lectura, max_real, pares y dos réplicas
en los dos motores y exige igualdad estricta.
"""

from __future__ import annotations

import json
from typing import Any, Callable

import pytest

from motor.azar import mulberry32
from motor.prediccion import (
    cargar_parametros,
    carrera_de,
    contar_max_real,
    leer_alumnos,
    leer_mallas,
    numero_,
    preparar_incompatibles,
    simular_replica,
)
from apoyo_prediccion import afirmar_igual, ser, ser_fila, ser_lectura

CLAVES = ["A100", "A200", "B100", "B200", "C100", "C200", "D100", "OPT_4CR_1", "ICD3153", "ICI3170"]
CARRERAS_MALLA = ["ICI", "ICD", "INF", "ICI_", "INF_", "XYZ", "12", "ici", ""]
NOMBRES = ["INGENIERÍA CIVIL INFORMÁTICA", "Ingeniería de Ejecución en Informática", "CIENCIA DE DATOS",
           "INFORMATICA", "ARQUITECTURA", "", "12", "CIVIL\rINFORMATICA"]
GUARDADOS = {
    "N_OPTATIVOS": [0, 1, 2, 4, 6, None, "3"],
    "MAX_CREDITOS": [10, 23, "15", None, 8.5],
    "PERIODO_IMPAR": [True, False, None],
    "RESTRINGIR_HOM_ADELANTO": [True, False, 0],
    "PROB_DEL_CURSO_REAL": [True, False],
    "RUIDO_PROB": [0, 0.1, 0.5, "0.2"],
    "RUIDO_PRIORIDAD": [0, 0.1, 1],
    "PESO_PRERREQ": [0, 0.1, 2],
    "SEMILLA": [1, 12345, 4294967295, -5, "7"],
    "INGRESOS": [{"ICI": 1, "ICD": 2}, {"XYZ": 1, "INF": "1"}, None, {"ICI": 2.5}],
}


def _escenario(rnd: Callable[[], float]) -> dict[str, Any]:
    def elegir(xs: list[Any]) -> Any:
        return xs[int(rnd() * len(xs))]

    def subconjunto(xs: list[str], p: float) -> str:
        return ", ".join(x for x in xs if rnd() < p)

    mallas: list[list[Any]] = [["Clave", "Cr.", "Pre-requisitos", "Semestre", "Homologaciones", "SeDicta?",
                                "Se Dicta Homologable?", "Carrera", "prob_aprob"]]
    for _ in range(10 + int(rnd() * 20)):
        mallas.append([
            elegir(CLAVES + [""]), elegir([3, 4, 5, "4,5", "x", "", 6]), subconjunto(CLAVES, 0.15),
            elegir([1, 2, 3, 4, 5, -1, 2.5, "", "3", 1, 2]) if rnd() > 0.03 else "Infinity",
            elegir(["", "", "H1", "H2", "A100"]), elegir(["SI", "SI", "NO", "HOM", "si", ""]),
            subconjunto(CLAVES + ["NOEX"], 0.2), elegir(CARRERAS_MALLA), elegir([0.5, 0.9, "0,3", "", 1, 0, "abc"]),
        ])
    alumnos: list[list[Any]] = [["carrera", "codigo", "claves_cursando", "claves_no_aprobadas", "opt_faltantes"]]
    for _ in range(4 + int(rnd() * 12)):
        cursando = [c + elegir(["-1", "-2", "-1-3"]) for c in CLAVES + ["H1", "OII100"] if rnd() < 0.15]
        alumnos.append([
            elegir(NOMBRES), elegir(["101-1", "101-2", "", 101]), ", ".join(cursando),
            subconjunto(CLAVES + ["ZZZ"], 0.4), elegir([0, 1, 2, 3, 4, 5, 2.5, "2,7", -1, "abc", ""]),
        ])
    horario: list[list[Any]] = [["", "", "", "S1", "", "S2", "S3"], ["", "", "Bloque", "Curso", "Act", "Curso", "curso"]]
    for clave in ["Lu 1 - 2", "Lu 3 - 4", "Ma 1 - 2", "Mi 1 - 2", "Ju 1 - 2", "Vi 1 - 2", "Sa 1 - 2"]:
        fila: list[Any] = [clave, "", ""]
        for _ in range(4):
            fila.append(elegir(CLAVES[:7]) + elegir(["-XX", "-XX", "-1", ""]) if rnd() < 0.6 else "")
        horario.append(fila)
    guardados = {k: elegir(v) for k, v in GUARDADOS.items() if rnd() < 0.5}
    return {"datos": {"mallas": mallas, "alumnos": alumnos, "horario": horario},
            "guardados": json.dumps(guardados), "replicas": 2}


def _simular_py(esc: dict[str, Any]) -> Any:
    try:
        par = cargar_parametros(json.loads(esc["guardados"]))
        d = esc["datos"]
        lec = leer_mallas(d["mallas"], par)
        alu = leer_alumnos(d["alumnos"], lec["mallas"])
        inc = preparar_incompatibles(d["horario"])
        max_real = contar_max_real(lec["mallas"], lec["homolMap"], alu["alumnos"])
        rnd = mulberry32(par["SEMILLA"])
        ausentes: dict[str, int] = {}
        replicas = []
        for _ in range(esc["replicas"]):
            filas, carreras = simular_replica(alu["alumnos"], lec, par, inc, rnd, ausentes)
            replicas.append({
                "filas": [ser_fila(f) for f in filas], "carrerasFila": carreras, "ausentes": ser(ausentes),
                "saltados": ser(inc.saltados), "niveles": ser([a.get("nivel") for a in alu["alumnos"]]),
            })
        return {"lectura": ser_lectura(lec), "alumnos": ser(alu), "maxReal": ser(max_real),
                "pares": ser(inc.pares), "replicas": replicas}
    except (ValueError, TypeError) as e:
        return {"error": str(e)}


def test_diferencial_con_escenarios_al_azar(legacy_prediccion):
    rnd = mulberry32(20261214)
    escenarios = [_escenario(rnd) for _ in range(60)]
    esperados = legacy_prediccion(escenarios)
    errores = 0
    for i, (esc, esp) in enumerate(zip(escenarios, esperados)):
        obtenido = _simular_py(esc)
        if "error" in esp or "error" in obtenido:
            assert ("error" in esp) == ("error" in obtenido), (i, esp, obtenido)
            if esp["error"].startswith("MALLAS"):
                assert obtenido["error"] == esp["error"]
            errores += 1
            continue
        afirmar_igual(obtenido, esp)
    assert errores < len(escenarios) // 2  # la mayoría de los escenarios se simula entera


@pytest.mark.parametrize("valor, esperado", [
    ("4abc", 4), ("1,5,2", 1.5), (" 2,7 ", 2.7), ("-.5", -0.5), ("1e", 1), ("1.e2", 100.0),
    ("Infinity", float("inf")), ("+Infinityx", float("inf")), ("abc", 9), ("", 9), (None, 9),
    (True, 9), (3, 3), (2.5, 2.5), ("0x10", 0),
])
def test_numero_como_parse_float(valor, esperado):
    assert numero_(valor, 9) == esperado


def test_numero_y_carrera_en_vivo(legacy_prediccion_expr):
    valores = ["4abc", "1,5,2", " 2,7 ", "-.5", "1e", "1.e2", "abc", "", None, True, 3, "0x10", "١٢"]
    afirmar_igual([numero_(v, 9) for v in valores],
                  legacy_prediccion_expr("V.map(v => numero_(v, 9))", V=valores))
    nombres = [["INGENIERÍA CIVIL INFORMÁTICA", "101-1"], ["civil informática", ""], ["Ｉｎｆｏｒｍáｔｉｃａ", ""],
               ["Ingeniería Civil en Ciencia de Datos", "101-1"], ["ı-INFORMATICA", ""], ["straße informatica", ""]]
    afirmar_igual([carrera_de(n, p) for n, p in nombres],
                  legacy_prediccion_expr("N.map(([n, p]) => carreraDe_(n, p))", N=nombres))


def test_ruido_nan_vale_cero_como_en_js(legacy_prediccion):
    """Revisión de la Sesión 14a (H1): con ``RUIDO_PROB`` no numérico el ruido es ``NaN`` y
    ``ruido.get(clave) || 0`` de JS da 0; en Python ``nan or 0`` daba ``nan`` y el alumno
    reprobaba siempre lo que cursa."""
    malla_enc = ["Clave", "Cr.", "Pre-requisitos", "Semestre", "Homologaciones", "SeDicta?",
                 "Se Dicta Homologable?", "Carrera", "prob_aprob"]
    alumnos_enc = ["carrera", "codigo", "claves_cursando", "claves_no_aprobadas", "opt_faltantes"]
    esc = {"datos": {
        "mallas": [malla_enc, ["A100", 5, "", 1, "H1", "SI", "", "ICI", 0.9],
                   ["B100", 5, "A100", 2, "", "SI", "", "ICI", 0.9], ["H1", 5, "", 1, "", "SI", "", "ICD", 0.8]],
        "alumnos": [alumnos_enc, ["CIVIL INFORMATICA", "", "A100-1", "A100, B100", 0],
                    ["CIVIL INFORMATICA", "", "H1-2", "A100, B100", 0]],
        "horario": [["", "S1"], ["", "Curso"], ["Lu 1 - 2", "X-XX"]]},
        "guardados": json.dumps({"RUIDO_PROB": "abc"}), "replicas": 2}
    obtenido = _simular_py(esc)
    afirmar_igual(obtenido, legacy_prediccion([esc])[0])
    assert [f["siglas"] for f in obtenido["replicas"][0]["filas"]] == [["B100"], ["A100"]]
