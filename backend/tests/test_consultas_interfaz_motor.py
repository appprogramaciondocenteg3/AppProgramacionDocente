"""Funciones del motor de la Sesión 13e (specs/consultas-interfaz).

Las portadas (``siglasPorTipo``, ``tipoProfesor`` y ``alumnosConClase``) se comparan en vivo con
``PF_App.html`` en Node (``legacy_consultas``), sobre grillas inventadas. Las nuevas se prueban
contra las portadas de las que salen (``choques_principales``, ``sobrecupo_total``) y con casos a mano.
"""

from __future__ import annotations

import copy

import pytest

from apoyo import a_js, json_js
from apoyo_diagnosticos import escenario_diag_js, escenario_diag_py, grilla_diagnosticos
from motor.azar import mulberry32
from motor.catalogo import NORMALIZACION_ANTIGUA, normalizacion_de
from motor.metricas import estado_desde_fotografia
from motor.config import config_por_defecto
from motor.diagnosticos import (
    alumnos_con_clase, armar_analisis, candidatos_agregar, choques_por_par, clases_con_sobrecupo,
    directorio_por_nombre, info_salas, siglas_por_tipo, sin_carrera_comun, sobrecupo_total, tipo_profesor,
)
from motor.resumen.choques import choques_principales

DIRECTORIO = [{"nombre": "Ana", "correo": "ana@x.cl", "tipo": "Profesor de Planta"},
              {"nombre": "BRUNO", "correo": "", "tipo": "agregado"},  # minúsculas: no es AGREG
              {"nombre": "Carla", "correo": "", "tipo": "AGREGADO PART TIME"},
              {"nombre": "carla", "correo": "", "tipo": ""},  # la última gana
              {"nombre": "Eva", "correo": "", "tipo": "PLANTA"}]


def _con_tipos(h):
    """La grilla con siglas en las dos columnas de disponibilidad (33 planta, 34 agregados) y más profesores."""
    g = copy.deepcopy(h)
    for f in range(2, len(g)):
        g[f][34] = ["B, x", "", " D ", "A,B"][f % 4]
    for i, (s, n) in enumerate([("B", "BRUNO"), ("C", "Carla"), ("D", "Diego"), ("E", "eva"), ("F", "Fabio")]):
        if 3 + i < len(g):
            g[3 + i][36], g[3 + i][37] = s, n
    return g


@pytest.mark.parametrize("semilla", [1, 2, 3])
def test_tipo_de_profesor_en_vivo(semilla, legacy_consultas) -> None:
    h, pred, extra = grilla_diagnosticos(semilla)
    h = _con_tipos(h)
    e = escenario_diag_py(h, pred, extra)
    nombres = [*e["rec"]["nombrePorSigla"].values(), "ana", "Nadie", "", "x", "F"]
    siglas = siglas_por_tipo(h)
    py = {"siglas": siglas,
          "tipos": [tipo_profesor(n, directorio_por_nombre(DIRECTORIO), e["rec"], siglas) for n in nombres]}
    js = legacy_consultas(escenario_diag_js(h, pred, extra)
                          + f"D.directorio = {a_js(DIRECTORIO)}; var N = {a_js(nombres)};"
                          "({siglas: siglasPorTipo(), tipos: N.map(tipoProfesor)})")
    assert json_js(py) == json_js(js)
    assert {"PLANTA", "AGREGADO", ""} <= set(py["tipos"])


def test_sin_columnas_de_disponibilidad_no_hay_siglas() -> None:
    h, _, _ = grilla_diagnosticos(1)
    for fila in h:
        del fila[33:35]
    assert siglas_por_tipo(h) == {"planta": {}, "agregado": {}}


@pytest.mark.parametrize("semilla", [1, 2, 4])
def test_alumnos_con_clase_en_vivo(semilla, legacy_consultas) -> None:
    h, pred, extra = grilla_diagnosticos(semilla)
    e = escenario_diag_py(h, pred, extra)
    cat, ctx = e["cat"], e["ctx"]
    grupos = [cat["asignaturas"][:1], cat["asignaturas"][1:4], [*cat["asignaturas"][:2], "NOX0000"], []]
    replicas = 3
    totales = []
    for asignaturas in grupos:
        py = alumnos_con_clase(cat, ctx["indice"], ctx["fotografia"], asignaturas)
        js = legacy_consultas(escenario_diag_js(h, pred, extra) + f"ctx.replicas = {replicas}; alumnosConClase()",
                              vista={"asignaturas": {a: True for a in asignaturas}, "combinacion": None})
        # El original divide por R; el motor da alumnos simulados.
        assert json_js({"total": py["total"] / replicas,
                        "porBloque": {str(b): n / replicas for b, n in py["porBloque"].items()}}) == json_js(js)
        totales.append(py["total"])
    assert totales[0] > 0 and totales[1] > 0 and totales[-1] == 0  # que el caso cubra algo


def _foto_al_azar(paralelos, semilla, alumnos=300):
    """Una fotografía con choques: cada alumno con 2 a 6 paralelos al azar (puede repetir uno)."""
    rnd = mulberry32(semilla)
    return [[paralelos[int(rnd() * len(paralelos))] for _ in range(2 + int(rnd() * 5))] for _ in range(alumnos)]


def test_choques_por_par_contiene_a_los_de_choques_top() -> None:
    """Sin los de servicio y cortada a 10, la lista es la de ``choques_principales``."""
    for semilla in (1, 2, 3):
        h, pred, extra = grilla_diagnosticos(semilla)
        e = escenario_diag_py(h, pred, extra)
        norm = normalizacion_de(e["cat"])
        paralelos = [*e["cat"]["paralelos"], "MAT1002-XX", "FIS1001-XX"]  # dos de servicio, sin clases
        bpp = {**e["cat"]["bloquesPorParalelo"], "MAT1002-XX": [0, 3], "FIS1001-XX": [0, 3]}
        foto = _foto_al_azar(paralelos, semilla) + [["MAT1002-XX", "FIS1001-XX"]] * 400
        todos = choques_por_par(foto, bpp, normalizacion=norm)
        top = choques_principales(foto, bpp, 10, normalizacion=norm)
        assert todos[0]["servicio"] is True and todos[0]["alumnos"] >= 400
        sin_servicio = [{k: v for k, v in x.items() if k != "servicio"} for x in todos if not x["servicio"]]
        assert len(todos) > 10
        # El mismo contenido y el mismo orden de pares (las claves de cada par van en otro orden).
        assert sin_servicio[:10] == [{k: v for k, v in x.items() if k != "servicio"} for x in top]


def test_choques_por_par_a_mano() -> None:
    bpp = {"AAA1001-01": [0, 1], "BBB2002-01": [0, 1], "MAT1002-XX": [3], "FIS1001-XX": [3], "CCC3003-01": [5]}
    foto = [["AAA1001-01", "BBB2002-01"], ["BBB2002-01", "AAA1001-01", "AAA1001-01"],
            ["MAT1002-XX", "FIS1001-XX"], ["CCC3003-01"], []]
    r = choques_por_par(foto, bpp, normalizacion=NORMALIZACION_ANTIGUA)
    # Como ``pfChoquesPrincipales_``, un paralelo repetido en el alumno cuenta una vez por cada copia.
    assert r[0] == {"a": "AAA1001-01", "b": "BBB2002-01", "alumnos": 3, "servicio": False,
                    "bloques": [{"idBloque": 0, "bloque": "Lu 1 - 2", "alumnos": 3},
                                {"idBloque": 1, "bloque": "Lu 3 - 4", "alumnos": 3}]}
    assert r[1]["a"] == "FIS1001-XX" and r[1]["servicio"] is True and len(r) == 2


def test_sobrecupo_por_clase_suma_el_total() -> None:
    for semilla in (1, 2, 3, 5):
        h, pred, extra = grilla_diagnosticos(semilla)
        e = escenario_diag_py(h, pred, extra)
        salas = info_salas(h, e["cat"])
        lista = clases_con_sobrecupo(h, e["cat"], salas)
        total = sobrecupo_total(h, e["cat"], salas)
        assert (len(lista), sum(x["faltan"] for x in lista)) == (total["clases"], total["alumnos"])
        assert all(x["faltan"] == x["est"] - x["capacidad"] > 0 for x in lista)
    assert lista


@pytest.mark.parametrize(("carreras", "esperado"), [
    ({"A": ["ICI"], "B": ["ICD"]}, True),
    ({"A": ["ICI", "ICD"], "B": ["ICD"]}, False),
    ({"A": ["ICI"], "B": []}, False),  # B sin carrera no cuenta
    ({}, False),  # ninguna con carrera: no se avisa
    ({"A": ["ICI"], "B": ["ICD", "ICI"], "C": ["ICD"]}, True),
])
def test_sin_carrera_comun(carreras, esperado) -> None:
    assert sin_carrera_comun({"carrerasAsignaturas": carreras}, ["A", "B", "C"]) is esperado


def test_candidatos_agregar() -> None:
    h, pred, extra = grilla_diagnosticos(2)
    e = escenario_diag_py(h, pred, extra)
    r = candidatos_agregar(e["cfg"], e["cat"])
    assert set(r) == {"sinHorario", "faltanHoras", "prestacionSinHorario"}
    totales = [x["totalFaltante"] for x in r["sinHorario"]]
    assert totales == sorted(totales, reverse=True)
    assert all(x["totalFaltante"] > 0 and x["faltan"] for x in r["faltanHoras"])
    assert r["sinHorario"] or r["prestacionSinHorario"]
    for x in r["sinHorario"] + r["faltanHoras"] + r["prestacionSinHorario"]:
        assert x["mallas"] in ("ausente", "cero", "presente")
    # Una asignatura sin horas en MALLAS: «ausente»; con todas en 0: «cero».
    cfg = {**e["cfg"], "horasMallas": {}}
    assert all(x["mallas"] == "ausente" for x in candidatos_agregar(cfg, e["cat"])["sinHorario"])
    cero = {a: {"CATEDRA": 0} for a in e["cat"]["asignaturas"]}
    assert all(x["mallas"] == "cero" for x in candidatos_agregar({**e["cfg"], "horasMallas": cero}, e["cat"])["sinHorario"])


def test_analisis_sin_destinos_no_cambia_lo_demas() -> None:
    h, pred, extra = grilla_diagnosticos(1)
    e = escenario_diag_py(h, pred, extra)
    ctx = {**e["ctx"], "replicas": 1, "busquedaLocal": False, "bloquesFoto": None,
           "estado": estado_desde_fotografia(e["foto"], e["cat"]["bloquesPorParalelo"], e["cfg"]["ventanaIdeal"])}
    p = next(x for x in e["cat"]["entradas"] if not x["replica"])
    con = armar_analisis(ctx, p["paralelo"], p["bloque"], {"reubicar": True})
    sin = armar_analisis(ctx, p["paralelo"], p["bloque"], {"reubicar": True}, destinos=False)
    assert sin["sugerencias"] is None and con["sugerencias"]
    assert {k: v for k, v in sin.items() if k != "sugerencias"} == {k: v for k, v in con.items() if k != "sugerencias"}


def test_config_por_defecto_no_tiene_directorio() -> None:
    assert "directorio" not in config_por_defecto()
