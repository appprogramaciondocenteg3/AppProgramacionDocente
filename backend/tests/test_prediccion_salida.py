"""Paridad de la salida de la predicción (Sesión 14b) con G-18…G-21.

G-18 y G-19 corren ``ejecutarPrediccion_`` completo sobre ``fixtures/prediccion-a/`` (con
``grilla.json`` como HorariosYSalas) y registran lo que escribe en PREDICCION; además leen
A:B como ``pfLeerPrediccion_`` y la pasan por la fotografía antigua. Aquí se hace lo mismo
con el motor, de punta a punta: ``generar_prediccion`` → ``matriz_prediccion`` →
``cursos_por_alumno`` → ``construir_fotografia``. G-20 es ``textoIncompatibles_`` y G-21
``guardarParametrosPrediccion`` (specs/prediccion-salida).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from apoyo_prediccion import afirmar_igual, ser
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.fotografia import construir_fotografia, cursos_por_alumno
from motor.prediccion import (
    ENCABEZADO_PREDICCION,
    Incompatibles,
    generar_prediccion,
    matriz_prediccion,
    texto_incompatibles,
    validar_parametros,
)

RAIZ = Path(__file__).resolve().parents[2]
FIXTURE = RAIZ / "fixtures" / "prediccion-a"


def _leer(nombre: str) -> Any:
    with (FIXTURE / nombre).open(encoding="utf-8") as f:
        return json.load(f)


MALLAS = _leer("mallas.json")
ALUMNOS = _leer("alumnos.json")
GRILLA = _leer("grilla.json")


def _guardados(texto: str | None) -> Any:
    """Lo que da ``JSON.parse`` del texto guardado (o ``{}`` sin texto, como el ``try``)."""
    return {} if texto is None else json.loads(texto)


def _corrida(esperado_caso: dict[str, Any]) -> dict[str, Any]:
    return generar_prediccion(MALLAS, ALUMNOS, GRILLA, _guardados(esperado_caso["entradas"]["guardados"]))


@pytest.mark.parametrize("id_caso", ["G-18", "G-19"])
class TestCorridaCompleta:
    def test_asignaciones_a_b(self, esperado, id_caso):
        e = esperado(id_caso)
        afirmar_igual(_corrida(e)["asignaciones"], e["resultado"]["asignaciones"])

    def test_resumen_etiquetas_totales_y_matriz(self, esperado, id_caso):
        e = esperado(id_caso)["resultado"]
        p = _corrida(esperado(id_caso))
        afirmar_igual([[x["clave"], x["sem"]] for x in p["etiquetas"]], e["etiquetasFila"])
        afirmar_igual([[x["clave"] for x in p["etiquetas"]], [x["sem"] for x in p["etiquetas"]]], e["etiquetasColumna"])
        afirmar_igual(p["resumen"]["encabezado"], e["encabezado"])
        afirmar_igual(p["resumen"]["totales"], e["totales"])
        afirmar_igual(p["resumen"]["matriz"], e["matriz"])
        assert p["resumen"]["nFilas"] == p["resumen"]["nCols"] == len(e["matriz"])

    def test_texto_y_registro(self, esperado, id_caso):
        e = esperado(id_caso)["resultado"]
        p = _corrida(esperado(id_caso))
        assert p["texto"] == e["texto"]
        assert ([p["registro"]] if p["registro"] is not None else []) == e["logger"]

    def test_max_real_con_ingresos(self, esperado, id_caso):
        e = esperado(id_caso)["resultado"]
        afirmar_igual(ser(_corrida(esperado(id_caso))["maxReal"]), e["maxReal"])

    def test_punta_a_punta_prediccion_a_fotografia(self, esperado, id_caso):
        e = esperado(id_caso)["resultado"]["puntaAPunta"]
        p = _corrida(esperado(id_caso))
        datos = matriz_prediccion(p["asignaciones"])
        # La fila 0 (encabezado) se salta; A1:B1 de la hoja antigua queda vacía.
        afirmar_igual(datos[1:], e["datos"][1:])
        cfg = config_por_defecto()
        catalogo = construir_catalogo(GRILLA, cfg)
        cursos = cursos_por_alumno(datos, catalogo, cfg)
        afirmar_igual(cursos, e["cursos"])
        foto = construir_fotografia(cursos, catalogo, cfg)
        afirmar_igual(foto["fotografia"], e["fotografia"])
        afirmar_igual(foto["ocupacion"], e["ocupacion"])


def test_g18_optativos_en_a_b_y_no_en_la_fotografia(esperado):
    """V-20: los OPT_4CR_n salen en A:B y la fotografía los descarta (no tienen paralelo)."""
    p = generar_prediccion(MALLAS, ALUMNOS, GRILLA, {})
    con_opt = [a for a in p["asignaciones"] if "OPT_4CR_" in a[1]]
    assert con_opt and "OPT_4CR_3" in " ".join(a[1] for a in con_opt)
    assert not any(x["clave"].startswith("OPT_") for x in p["etiquetas"])
    cfg = config_por_defecto()
    cursos = cursos_por_alumno(matriz_prediccion(p["asignaciones"]), construir_catalogo(GRILLA, cfg), cfg)
    assert not any(c.startswith("OPT_") for fila in cursos for c in fila)


def test_entrega_r_semilla_y_encabezado(esperado):
    p = generar_prediccion(MALLAS, ALUMNOS, GRILLA, _guardados(esperado("G-19")["entradas"]["guardados"]))
    assert p["replicas"] == 3 and p["semilla"] == 99
    assert len(p["asignaciones"]) == 75
    assert matriz_prediccion(p["asignaciones"])[0] == ENCABEZADO_PREDICCION == ["alumno", "asignaturas"]


def test_corridas_seguidas_no_arrastran_el_nivel():
    """Aviso de la revisión 14a: cada corrida lee los alumnos de nuevo."""
    otra = {"SEMILLA": 99, "N_SIMULACIONES": 2}
    sola = generar_prediccion(MALLAS, ALUMNOS, GRILLA, otra)
    generar_prediccion(MALLAS, ALUMNOS, GRILLA, {"N_SIMULACIONES": 3})
    despues = generar_prediccion(MALLAS, ALUMNOS, GRILLA, otra)
    assert despues["asignaciones"] == sola["asignaciones"]
    assert despues["texto"] == sola["texto"]


@pytest.mark.parametrize("alumnos,guardados", [
    ([ALUMNOS[0]], None),                     # ALUMNOS sin filas y sin ingresos de primer año
    ([ALUMNOS[0]], '{"INGRESOS":{"ABC":3,"10":2}}'),  # ingresos solo de carreras sin malla
    (ALUMNOS, '{"N_SIMULACIONES":"abc"}'),    # 0 réplicas (parámetros sin validar)
])
def test_sin_alumnos_simulados_falla_como_en_sheets(legacy_ejecutar_prediccion, alumnos, guardados):
    """Revisión de la 14b, H1: sin filas simuladas, ``escribirAsignaciones_`` pide a Sheets un
    rango de 0 filas y la corrida falla (no hay predicción). El motor tampoco la entrega."""
    js = legacy_ejecutar_prediccion(MALLAS, alumnos, GRILLA, guardados)
    assert js == {"error": "The number of rows in the range must be at least 1."}
    with pytest.raises(ValueError, match="no hay alumnos simulados"):
        generar_prediccion(MALLAS, alumnos, GRILLA, _guardados(guardados))


def test_solo_ingresos_de_primer_ano_como_en_node(legacy_ejecutar_prediccion):
    """Sin alumnos en ALUMNOS pero con ingresos sí hay filas: lo mismo que el original."""
    guardados = '{"N_SIMULACIONES":2,"INGRESOS":{"ICI":2,"INF":1}}'
    js = legacy_ejecutar_prediccion(MALLAS, [ALUMNOS[0]], GRILLA, guardados)
    p = generar_prediccion(MALLAS, [ALUMNOS[0]], GRILLA, _guardados(guardados))
    afirmar_igual(p["asignaciones"], js["asignaciones"])
    assert p["texto"] == js["texto"]


def _mallas_con_codigo_numerico() -> list[list[Any]]:
    """Copia los ramos de ICD como mallas «10» y «2» (claves de índice en JS)."""
    extra = [f[:8] + [car] + f[9:] for f in MALLAS[1:] if f[8] == "ICD" for car in ("10", "2")]
    return MALLAS + extra


def _alumnos_con_carreras_raras() -> list[list[Any]]:
    """``sinCarrera`` con nombres numéricos y del prototipo (``constructor`` dos veces)."""
    nombres = ("2024x", "100", "abc", "constructor", "constructor", "toString", "__proto__", "7", "0", "01")
    return ALUMNOS + [["Z", "", n, "ICI1110", "", 0] for n in nombres]


def _alumnos_con_ausentes() -> list[list[Any]]:
    """Más de 20 claves ausentes de la malla, con empates (orden estable y tope de 20)."""
    claves = [f"ZZ{i:02d}" for i in range(25)]
    return ALUMNOS + [
        ["Y1", "101-2", "INGENIERÍA CIVIL INFORMÁTICA", ", ".join(claves), "", 0],
        ["Y2", "101-2", "INGENIERÍA CIVIL INFORMÁTICA", ", ".join(reversed(claves[5:])), "", 0],
        ["Y3", "", "INGENIERÍA EN CIENCIA DE DATOS", ", ".join(claves[10:3:-1]), "", 0],
    ]


@pytest.mark.parametrize("mallas,alumnos,guardados", [
    (MALLAS, ALUMNOS, '{"N_SIMULACIONES":2.5}'),
    (MALLAS, ALUMNOS, '{"N_SIMULACIONES":" 0x2 ","SEMILLA":"0x1F"}'),
    (MALLAS, ALUMNOS, '{"N_SIMULACIONES":2,"INGRESOS":{"ICI":2,"constructor":0.3,"__proto__":{"INF":4}}}'),
    (MALLAS, ALUMNOS, '{"N_SIMULACIONES":2,"INGRESOS":{"ICI":0.5,"INF":-0.5,"ICD":"0x2"}}'),
    (_mallas_con_codigo_numerico(), ALUMNOS, '{"N_SIMULACIONES":2,"INGRESOS":{"ICI":1,"10":2,"2":1,"2024":1}}'),
    (MALLAS, _alumnos_con_carreras_raras(), '{"N_SIMULACIONES":2}'),
    (MALLAS, _alumnos_con_ausentes(), '{"N_SIMULACIONES":2.5}'),
], ids=["N decimal", "N y semilla hex", "INGRESOS del prototipo", "INGRESOS .5",
        "mallas numericas", "sinCarrera rara", "ausentes"])
def test_corrida_en_vivo_como_node(legacy_ejecutar_prediccion, mallas, alumnos, guardados):
    """Revisión de la 14b: casos límite de JS en la corrida completa, en vivo con Node
    (texto, A:B, totales, matriz y la línea del ``Logger``)."""
    js = legacy_ejecutar_prediccion(mallas, alumnos, GRILLA, guardados)
    p = generar_prediccion(mallas, alumnos, GRILLA, _guardados(guardados))
    assert p["texto"] == js["texto"]
    assert ([p["registro"]] if p["registro"] is not None else []) == js["logger"]
    afirmar_igual(p["asignaciones"], js["asignaciones"])
    afirmar_igual(p["resumen"]["totales"], js["totales"])
    afirmar_igual(p["resumen"]["matriz"], js["matriz"])


# ---------- G-20: textoIncompatibles_ ----------

_PAR = {"a": "FIS1110", "b": "QUI1000", "bloques": ["Lu 1 - 2", "Mi 1 - 2"]}
_SALTADOS = {"QUI1000|FIS1110": 5, "MAT2002|FIS1110": 1, "FIS1110|QUI1000": 9, "QUI1000|MAT2002": 4,
             "ABC": 6, "A|B|C": 9}
# Los mismos estados que ESTADOS_INCOMPAT de tools/paridad/esperados-prediccion-salida.js:
# (activo, solo_servicio, N_SIMULACIONES, pares, saltados).
_ESTADOS = [
    (False, True, 20, [_PAR], _SALTADOS),
    (True, True, 20, [], {}),
    (True, True, 20, [_PAR, {"a": "ICI1110", "b": "MAT1001", "bloques": ["(a mano)"]}], {}),
    (True, False, 20, [_PAR], {}),
    (True, True, 20, [_PAR], _SALTADOS),
    (True, True, 0, [_PAR], _SALTADOS),
    (True, True, "4", [_PAR], _SALTADOS),
    (True, False, 40, [_PAR], {"QUI1000|FIS1110": 1, "FIS1110|QUI1000": 3}),
]


@pytest.mark.parametrize("i", range(len(_ESTADOS)))
def test_g20_texto_incompatibles(esperado, i):
    activo, solo, n, pares, saltados = _ESTADOS[i]
    inc = Incompatibles(pares=[dict(x) for x in pares], saltados=dict(saltados))
    e = esperado("G-20")["resultado"]["textos"][i]
    assert texto_incompatibles(inc, n, activo=activo, solo_servicio=solo) == e["texto"], e["caso"]


# ---------- G-21: guardarParametrosPrediccion ----------

def _validar(entrada: dict[str, Any]) -> dict[str, Any]:
    try:
        return {"valor": validar_parametros(entrada)}
    except ValueError as err:
        return {"error": str(err)}


def test_g21_validar_parametros(esperado):
    e = esperado("G-21")
    entradas = e["entradas"]["parametros"]
    resultados = e["resultado"]["resultados"]
    assert len(entradas) == len(resultados)
    for entrada, res in zip(entradas, resultados):
        obtenido = _validar(entrada)
        assert list(obtenido) == list(res), (entrada, obtenido, res)
        afirmar_igual(obtenido, res)


@pytest.mark.parametrize("campo,valor", [("RUIDO_PROB", [0.2]), ("N_SIMULACIONES", {}), ("SEMILLA", [5])])
def test_validar_rechaza_listas_y_objetos(campo, valor):
    """[PROP] JS los convertiría con Number; aquí se rechazan con el mensaje del campo."""
    entrada = dict(json.loads(json.dumps(esperado_base())))
    entrada[campo] = valor
    with pytest.raises(ValueError, match="debe"):
        validar_parametros(entrada)


def esperado_base() -> dict[str, Any]:
    return {"N_SIMULACIONES": 20, "SEMILLA": 12345, "MAX_CREDITOS": 23, "RUIDO_PROB": 0.1,
            "RUIDO_PRIORIDAD": 0.1, "PESO_PRERREQ": 0.1, "PROB_DEL_CURSO_REAL": True,
            "PERIODO_IMPAR": True, "RESTRINGIR_HOM_ADELANTO": True, "N_OPTATIVOS": 4,
            "INGRESOS": {"ICI": 0, "ICD": 0, "INF": 0}}


def test_validados_sirven_al_motor():
    """Lo que devuelve validar_parametros se guarda y carga sin que numero_js lance."""
    limpio = validar_parametros(esperado_base() | {"INGRESOS": {"ICI": 1}, "N_SIMULACIONES": 2})
    p = generar_prediccion(MALLAS, ALUMNOS, GRILLA, json.loads(json.dumps(limpio)))
    assert p["replicas"] == 2
