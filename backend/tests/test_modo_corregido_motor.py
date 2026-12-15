"""Sesión RC1b (specs/modo-corregido-motor): el modo ``"v09"`` de punta a punta.

Casos calculados a mano en el SPEC, sobre grillas inventadas con ``FIN100-14-01``,
``IER010-100`` (junto a ``IER010-1``), ``MAT1002-X`` y ``MAT1003-X`` (de servicio) y una celda
inválida ``FIN100-1401``. Con ``modoNormalizacion: "v09"`` el catálogo, la fotografía, los
diagnósticos, los movimientos, el resumen, la exportación y los cambios ven los mismos ids y
asignaturas; sin la clave (o con ``"antiguo"``) todo es como antes (A10).
"""

import json
from typing import Any

import pytest

from motor.cambios import (eliminar_clase, invertir_profesores, mover_clase, mover_en_grilla, opciones_sala,
                           paralelos_sin_horario, trabajo_inicial, validar_mover, validar_origen)
from motor.cambios.mover import columna_replica
from motor.catalogo import (NORMALIZACION_ANTIGUA, Normalizacion, ParaleloInvalido, columnas_replica,
                            construir_catalogo, normalizacion_de, normalizacion_de_config, ocupacion_completa)
from motor.config import config_por_defecto
from motor.diagnosticos import (choques_de_malla, clases_movibles_de_sala, horas_faltantes, info_salas,
                                paralelos_sin_clases, por_que_reparto, profesores_asig, revisar_horas,
                                sugerencias_salas_propias, texto_choque_malla, texto_paralelo)
from motor.exportar import clases_visibles, tabla_horarios
from motor.exportar.tablas import codigo_tabla
from motor.fotografia import construir_fotografia, cursos_por_alumno, estimaciones_por_fila, siglas_invalidas
from motor.metricas import estado_desde_fotografia
from motor.movimientos import aplicar_movimiento, conflictos_del_paralelo, contexto, mejor_destino
from motor.recursos import construir_recursos
from motor.resumen import armar_resumen
from motor.vigencia import huella_config_foto

VACIO = ["", "", "", "", ""]
MOTIVO_FIN = "FIN100-14 es una asignatura con guion: el paralelo se escribe FIN100-14-NN"
ENCABEZADO = ["Curso", "Actividad", "Profesores", "Sala", "Est"]


def _clase(curso: str, actividad: str, profesor: str, sala: str) -> list[Any]:
    return [curso, actividad, profesor, sala, 30]


def _fila(dia: str, *salas: list[Any]) -> list[Any]:
    return [dia, "", dia[3:]] + [x for s in salas for x in s]


def grilla() -> list[list[Any]]:
    """Tres salas (Curso en las columnas 3, 8 y 13) y cuatro filas de clases (SPEC, casos)."""
    return [
        ["", "", "", "S1", "capac: 30", "", "", "", "S2", "capac: 30", "", "", "", "S3", "capac: 30", "", "", ""],
        ["", "", "Bloque"] + ENCABEZADO * 3,
        _fila("Lu 1 - 2", _clase("FIN100-14-01", "CATEDRA", "ANA", "S1"),
              _clase("IER010-100", "CATEDRA", "BETO, DANI", "S2"), VACIO),
        _fila("Lu 3 - 4", _clase("MAT1002-X", "CATEDRA", "CARLA", "S1"), _clase("FIN100-1401", "CATEDRA", "ANA", "S2"),
              _clase("FIN100-14-01", "TALLER", "ANA", "S3")),
        _fila("Ma 1 - 2", _clase("IER010-100", "TALLER", "BETO, DANI", "S1"),
              _clase("IER010-1", "CATEDRA", "EVA", "S2"), VACIO),
        _fila("Mi 1 - 2", _clase("ICI1241-1", "CATEDRA", "ANA", "S1"), _clase("MAT1002-X", "CATEDRA", "CARLA", "S2"),
              _clase("MAT1003-X", "CATEDRA", "GINA", "S3")),
    ]


MATRICULA = [
    ["Alumno", "Asignaturas"],
    ["A1", "FIN100-14, IER010, MAT1002"],
    ["A2", "FIN100-1401, ICI1241"],
    ["A3", "FIN100-14-01, MAT1002"],
    ["A4", "MAT1002, MAT1003"],
    ["A5", "IER010"],
]


def config(**extra: Any) -> dict[str, Any]:
    cfg = config_por_defecto()
    cfg.update(extra)
    return cfg


def escenario(cfg: dict[str, Any], h: list[list[Any]] | None = None) -> dict[str, Any]:
    h = grilla() if h is None else h
    cat = construir_catalogo(h, cfg)
    foto = construir_fotografia(cursos_por_alumno(MATRICULA, cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    rec = construir_recursos(h, cat)
    return {"h": h, "cfg": cfg, "cat": cat, "foto": foto, "est": est, "rec": rec, "ctx": contexto(cat, foto, cfg, rec)}


@pytest.fixture(scope="module")
def v09() -> dict[str, Any]:
    return escenario(config(modoNormalizacion="v09"))


@pytest.fixture(scope="module")
def antiguo() -> dict[str, Any]:
    return escenario(config())


# --- catálogo ---

def test_catalogo_v09(v09):
    cat = v09["cat"]
    assert cat["asignaturas"] == ["FIN100-14", "IER010", "MAT1002", "ICI1241", "MAT1003"]
    assert cat["paralelos"] == ["FIN100-14-01", "IER010-100", "MAT1002-01", "IER010-01", "ICI1241-01", "MAT1003-01"]
    assert cat["bloquesPorParalelo"] == {"FIN100-14-01": [0, 1], "IER010-100": [0, 7], "MAT1002-01": [1, 14],
                                         "IER010-01": [7], "ICI1241-01": [14], "MAT1003-01": [14]}
    assert cat["cursoParalelos"]["IER010"] == ["IER010-100", "IER010-01"]
    assert cat["normalizacion"] == {"modo": "v09", "siglasConGuion": ["FIN100-14"],
                                    "servicio": ["MAT1002-01", "MAT1003-01"]}
    assert cat["invalidas"] == [{"texto": "FIN100-1401", "motivo": MOTIVO_FIN, "bloque": 1, "fila": 3, "columna": 8}]
    assert cat["excluidas"] == []


def test_catalogo_antiguo_sin_claves_nuevas(antiguo):
    cat = antiguo["cat"]
    assert cat["asignaturas"] == ["FIN100-14", "IER010-", "MAT1002", "FIN100-1", "IER010", "ICI1241", "MAT1003"]
    assert cat["paralelos"] == ["FIN100-14-01", "IER010-100", "MAT1002-0X", "FIN100-1401", "IER010-01",
                                "ICI1241-01", "MAT1003-0X"]
    assert "normalizacion" not in cat and "invalidas" not in cat
    assert normalizacion_de(cat) is NORMALIZACION_ANTIGUA


def test_antiguo_explicito_es_igual_que_ausente(antiguo):
    explicito = construir_catalogo(grilla(), config(modoNormalizacion="antiguo", siglasConGuion=["ABC1-2"]))
    assert json.dumps(explicito) == json.dumps(antiguo["cat"])  # también el orden de las claves


def test_normalizacion_del_catalogo(v09):
    norm = normalizacion_de(v09["cat"])
    assert norm == Normalizacion("v09", ("FIN100-14",), frozenset({"MAT1002-01", "MAT1003-01"}))
    assert norm.externo("MAT1002-01") and not norm.externo("FIN100-14-01")
    assert norm.curso("IER010-100") == "IER010"
    assert norm.paralelo_comparable("FIN100-1401") is None
    with pytest.raises(ParaleloInvalido):
        norm.paralelo("FIN100-1401")
    assert normalizacion_de_config(v09["cfg"]) == Normalizacion("v09")


@pytest.mark.parametrize("extra", [{"modoNormalizacion": "V09"}, {"modoNormalizacion": "nuevo"},
                                   {"modoNormalizacion": "v09", "siglasConGuion": "FIN100-14"},
                                   {"modoNormalizacion": "v09", "siglasConGuion": ["FIN100"]}])
def test_configuracion_invalida(extra):
    with pytest.raises(ValueError):
        construir_catalogo(grilla(), config(**extra))


# --- fotografía ---

def test_cursos_por_alumno(v09, antiguo):
    assert cursos_por_alumno(MATRICULA, v09["cat"], v09["cfg"]) == [
        ["FIN100-14", "IER010", "MAT1002"], ["ICI1241"], ["FIN100-14", "MAT1002"], ["MAT1002", "MAT1003"], ["IER010"]]
    # En el modo antiguo FIN100-14 se corta a FIN100, que no está en el catálogo (B-01).
    assert cursos_por_alumno(MATRICULA, antiguo["cat"], antiguo["cfg"]) == [
        ["IER010", "MAT1002"], ["ICI1241"], ["MAT1002"], ["MAT1002", "MAT1003"], ["IER010"]]


def test_siglas_invalidas(v09, antiguo):
    assert siglas_invalidas(MATRICULA, v09["cat"]) == [{"fila": 2, "texto": "FIN100-1401", "motivo": MOTIVO_FIN}]
    assert siglas_invalidas(MATRICULA, antiguo["cat"]) == []


def test_fotografia_v09(v09):
    # A1 toma IER010-01 (IER010-100 choca con FIN100-14-01 en el bloque 0); A5, el de menos ocupación.
    assert v09["foto"] == [["FIN100-14-01", "MAT1002-01", "IER010-01"], ["ICI1241-01"],
                           ["FIN100-14-01", "MAT1002-01"], ["MAT1002-01", "MAT1003-01"], ["IER010-100"]]


def test_estimaciones_por_fila(v09):
    norm = normalizacion_de(v09["cat"])
    r = estimaciones_por_fila(["MAT1002-X", "FIN100-1401"], v09["ctx"]["ocupacion"], 1, normalizacion=norm)
    assert r["valores"] == [[3], [""]]
    assert estimaciones_por_fila(["MAT1002-X"], v09["ctx"]["ocupacion"], 1)["valores"] == [[""]]


# --- diagnósticos ---

def test_revisar_horas_con_paralelos_de_cursos(v09, antiguo):
    # Revisión RC1b, H1: IER010-101 (CursosYProfes, sin clases) se revisa si su asignatura está
    # en el catálogo; en "v09" es IER010, en el antiguo «IER010-», que no está.
    mallas = {"IER010": {"CATEDRA": 4}}
    revision = revisar_horas(v09["cat"], mallas, ["IER010-101"])
    assert [(r["paralelo"], r["curso"], r["faltan"]) for r in revision] == [
        ("IER010-100", "IER010", 2), ("IER010-101", "IER010", 4), ("IER010-01", "IER010", 2)]
    assert [r["paralelo"] for r in revisar_horas(antiguo["cat"], mallas, ["IER010-101"])] == ["IER010-01"]


def test_revisar_horas(v09, antiguo):
    mallas = {"IER010": {"CATEDRA": 4, "TALLER": 2}, "FIN100-14": {"CATEDRA": 2, "TALLER": 2}}
    # En "v09" IER010-100 se compara con MALLAS de IER010 y le faltan 2 horas de cátedra.
    revision = revisar_horas(v09["cat"], mallas)
    assert [(r["paralelo"], r["curso"], r["faltan"]) for r in revision] == [("IER010-01", "IER010", 4),
                                                                            ("IER010-100", "IER010", 2)]
    # En el modo antiguo la asignatura de IER010-100 es «IER010-» (B-02).
    assert [(r["paralelo"], r["curso"]) for r in revisar_horas(antiguo["cat"], mallas)] == [("IER010-01", "IER010")]


def test_horas_faltantes(v09):
    cfg = {"horasMallas": {"IER010": {"CATEDRA": 4, "TALLER": 2}}}
    assert horas_faltantes(cfg, v09["cat"], "IER010-100") == {"CATEDRA": 2}


def test_paralelos_sin_clases(v09, antiguo):
    cursos = {"paralelosCursos": ["MAT1002-01", "MAT1002-02", "IER010-101"]}
    # En "v09", MAT1002-01 es el paralelo de MAT1002-X y tiene clases.
    assert paralelos_sin_clases(cursos, v09["cat"]) == ["IER010-101", "MAT1002-02"]
    assert paralelos_sin_clases(cursos, antiguo["cat"]) == ["IER010-101", "MAT1002-01", "MAT1002-02"]


def test_choques_de_malla(v09):
    cfg = {"semestresAsignaturas": {"FIN100-14": "1", "IER010": "1"},
           "carrerasAsignaturas": {"FIN100-14": ["ICI"], "IER010": ["ICI"]}}
    entradas = [e for e in v09["cat"]["entradas"] if e["bloque"] == 0]
    assert choques_de_malla(entradas, cfg, v09["cat"]) == [
        {"a": "FIN100-14-01", "b": "IER010-100", "semestre": "1", "carreras": ["ICI"], "sinAlternativa": True}]


def test_texto_choque_malla(v09, antiguo):
    x = {"a": "FIN100-14-01", "b": "IER010-100", "semestre": "1", "carreras": [], "sinAlternativa": False}
    # A1 lleva FIN100-14 e IER010 (en el paralelo IER010-01).
    assert "nadie lleva ambas" not in texto_choque_malla(x, v09["foto"], v09["cat"])["texto"]
    assert "nadie lleva ambas" in texto_choque_malla(x, antiguo["foto"], antiguo["cat"])["texto"]


def test_profesores_asig_lee_mallas_de_la_asignatura(v09):
    sin_taller = dict(v09["rec"], conTaller={})
    cfg = {"horasMallas": {"IER010": {"TALLER": 2}}}
    # Con taller en MALLAS de IER010, «BETO, DANI» es cátedra y taller: la cátedra es de BETO.
    assert profesores_asig("IER010-100", "CATEDRA", v09["cat"], sin_taller, cfg) == ["BETO"]


def test_con_taller(v09, antiguo):
    assert v09["rec"]["conTaller"] == {"FIN100-14-01": True, "IER010-100": True, "IER010-01": True}
    assert antiguo["rec"]["conTaller"] == {"FIN100-14-01": True, "IER010-100": True}


def test_por_que_reparto(v09):
    r = por_que_reparto(v09["ctx"], "IER010")
    assert [f["paralelo"] for f in r["filas"]] == ["IER010-01", "IER010-100"]
    assert [f["alumnos"] for f in r["filas"]] == [1, 1]
    # A1 (FIN100-14-01 en el bloque 0) chocaría en IER010-100; el IER010-100 de A5 es su propia asignatura.
    assert [f["chocarian"] for f in r["filas"]] == [0, 1]


def test_clases_movibles_de_sala(v09, antiguo):
    def movibles(e: dict[str, Any]) -> list[str]:
        salas_info = info_salas(e["h"], e["cat"])
        return [x["paralelo"] for x in clases_movibles_de_sala(3, e["h"], e["cat"], e["rec"], e["cfg"], salas_info)]

    # MAT1002-01 es de servicio y FIN100-1401 no se cargó.
    assert movibles(v09) == ["FIN100-14-01"]
    assert movibles(antiguo) == ["MAT1002-0X", "FIN100-1401", "FIN100-14-01"]


def test_sugerencias_salas_propias_no_sugieren_servicio():
    h = [["", "", "", "PISCIS 1", "capac: 30", "", "", "", "IBC 1", "capac: 40", "", "", ""],
         ["", "", "Bloque", "Curso", "Actividad", "Profesores", "Tipo Sala", "Est"] + ENCABEZADO,
         _fila("Lu 1 - 2", _clase("MAT1002-X", "CATEDRA", "CARLA", "PISCIS 1"), VACIO),
         _fila("Lu 3 - 4", _clase("ICI1241-1", "CATEDRA", "ANA", "PISCIS 1"), VACIO)]

    def sugeridos(cfg: dict[str, Any]) -> list[str]:
        cat = construir_catalogo(h, cfg)
        r = sugerencias_salas_propias(h, cat, construir_recursos(h, cat), cfg, info_salas(h, cat))
        return [s["e"]["paralelo"] for s in r["sugerencias"]]

    assert sugeridos(config(modoNormalizacion="v09")) == ["ICI1241-01"]
    assert sugeridos(config()) == ["MAT1002-0X", "ICI1241-01"]


def test_texto_y_codigo_del_paralelo(v09):
    norm = normalizacion_de(v09["cat"])
    assert texto_paralelo("IER010-100", normalizacion=norm) == "IER010-100"
    assert texto_paralelo("IER010-100") == "IER010--0"  # el modo antiguo corta 3 caracteres (B-02)
    assert texto_paralelo("MAT1002-01", normalizacion=norm) == "MAT1002-1"  # pregunta I6
    assert codigo_tabla("IER010-100", normalizacion=norm) == "IER 010-100"
    assert codigo_tabla("FIN100-14-01", normalizacion=norm) == codigo_tabla("FIN100-14-01")


# --- movimientos ---

def test_conflictos_marcan_el_servicio(v09):
    filas = {f["con"]: f["externo"] for f in conflictos_del_paralelo(v09["ctx"], "FIN100-14-01")["filas"]}
    assert filas == {"MAT1002-01": True}


def test_mejor_destino_no_mueve_servicio(v09):
    assert mejor_destino(v09["est"], v09["ctx"], "MAT1002-01") is None
    assert normalizacion_de(v09["ctx"]["catalogo"]).externo("MAT1002-01")


def test_aplicar_movimiento_reubicando(v09):
    mov = aplicar_movimiento(v09["est"], v09["ctx"], "IER010-100", 7, 21, {"reubicar": True})
    assert mov["bloquesPorParalelo"]["IER010-100"] == [0, 21]


# --- resumen y exportar ---

def test_resumen_omite_pares_de_servicio(v09, antiguo):
    def pares(e: dict[str, Any]) -> list[tuple[str, str]]:
        cat, foto = e["cat"], e["foto"]
        r = armar_resumen(cat, ocupacion_completa(cat, foto), e["est"], 1, True, 10, foto)
        return [(p["a"], p["b"]) for p in r["choquesTop"]]

    # MAT1002-01 y MAT1003-01 son de servicio los dos: el par no se muestra.
    assert pares(v09) == [("FIN100-14-01", "MAT1002-01")]
    assert pares(antiguo) == [("MAT1002-0X", "MAT1003-0X")]


def test_clases_visibles(v09, antiguo):
    sel = {"asignaturas": {"IER010": True}}

    def visibles(e: dict[str, Any]) -> dict[int, list[str]]:
        vis = clases_visibles(e["h"], e["cat"], e["rec"], sel)
        return {b: [x["paralelo"] for x in es] for b, es in vis.items() if es}

    assert visibles(v09) == {0: ["IER010-100"], 7: ["IER010-100", "IER010-01"]}
    assert visibles(antiguo) == {7: ["IER010-01"]}


def test_tabla_horarios(v09, antiguo):
    def tabla(e: dict[str, Any]) -> list[Any]:
        grupos = tabla_horarios(e["h"], e["cat"], e["rec"], e["cfg"], info_salas(e["h"], e["cat"]),
                                {"asignaturas": {"IER010": True}})
        return [(g["asignatura"], [f[0] for f in g["filas"]]) for g in grupos]

    assert tabla(v09) == [("IER010", ["IER 010-100", "IER 010-1"])]
    assert tabla(antiguo) == [("IER010", ["IER 010-1"])]


def _tabla(e: dict[str, Any], seleccion: dict[str, Any]) -> list[Any]:
    cfg = dict(e["cfg"], paralelosCursos=["IER010-101"])  # IER010-101 no tiene clases
    grupos = tabla_horarios(e["h"], e["cat"], e["rec"], cfg, info_salas(e["h"], e["cat"]), seleccion)
    return [(g["asignatura"], [f[0] for f in g["filas"]]) for g in grupos]


def test_tabla_horarios_con_paralelos_sin_horario(v09, antiguo):
    # Revisión RC1b, H1: los paralelos sin horario se agrupan por asignatura con el modo del
    # catálogo (en el antiguo, IER010-101 es de «IER010-» y no entra en la tabla de IER010).
    sel = {"asignaturas": {"IER010": True}}
    assert _tabla(v09, sel) == [("IER010", ["IER 010-100", "IER 010-1", "IER 010-101"])]
    assert _tabla(antiguo, sel) == [("IER010", ["IER 010-1"])]


def test_tabla_horarios_por_profesor(v09, antiguo):
    # Revisión RC1b, H1: la asignatura de una clase elegida por su profesor sale del modo del catálogo.
    sel = {"fuentes": {"PROF": True}, "profesores": {"BETO": True}}
    assert _tabla(v09, sel) == [("IER010", ["IER 010-100"])]
    assert _tabla(antiguo, sel) == [("IER010-", ["IER 010--0"])]


# --- cambios ---

def test_validar_origen(v09):
    p = {"paralelo": "MAT1002-01", "fila": 4, "columna": 4}
    norm = normalizacion_de_config(v09["cfg"])
    assert validar_origen(v09["h"], p, normalizacion=norm) == {"fila": 3, "columna": 3, "desde": 1}
    assert "error" in validar_origen(v09["h"], p)  # con el modo antiguo la celda es MAT1002-0X


def test_validar_mover_y_opciones_sala(v09):
    p = {"paralelo": "MAT1002-01", "fila": 4, "columna": 4, "destino": 7, "columnaDestino": 14}
    assert "error" not in validar_mover(v09["h"], v09["cfg"], v09["rec"], p)
    assert "error" not in opciones_sala(v09["h"], v09["cfg"], p)


def test_paralelos_sin_horario(v09):
    # MAT1002-X de CursosYProfes es MAT1002-01, que tiene clases; MAT1002-2 no.
    assert paralelos_sin_horario([["MAT1002-X"], ["MAT1002-2"]], "MAT1002", v09["cat"]) == [
        {"texto": "MAT1002-2", "numero": 2}]


def test_invertir_profesores(v09):
    trabajo = trabajo_inicial(v09["h"], MATRICULA, v09["cfg"], 1, True)
    assert invertir_profesores(trabajo, v09["cfg"], "IER010-100")["pendientes"][-1]["paralelo"] == "IER010-100"


def grilla_con_replica() -> list[list[Any]]:
    """``IBC 2-B`` es réplica de ``IBC 2-C`` (``salasReplica`` por defecto) y las dos dicen ``MAT1002-X``."""
    return [
        ["", "", "", "IBC 2-C", "capac: 30", "", "", "", "IBC 2-B", "capac: 30", "", "", ""],
        ["", "", "Bloque"] + ENCABEZADO * 2,
        _fila("Lu 1 - 2", _clase("MAT1002-X", "CATEDRA", "CARLA", "IBC 2-C"),
              _clase("MAT1002-X", "CATEDRA", "CARLA", "IBC 2-B")),
        _fila("Lu 3 - 4", VACIO, VACIO),
    ]


def test_replica_en_v09():
    h, cfg = grilla_con_replica(), config(modoNormalizacion="v09")
    norm = normalizacion_de_config(cfg)
    cat = construir_catalogo(h, cfg)
    assert [(e["paralelo"], e["replica"]) for e in cat["entradas"]] == [("MAT1002-01", False), ("MAT1002-01", True)]
    rep = columnas_replica(h, cfg)
    assert columna_replica(h, rep, 2, 3, "MAT1002-01", normalizacion=norm) == 8
    assert columna_replica(h, rep, 2, 3, "MAT1002-01") == -1  # el modo antiguo lee MAT1002-0X

    movida, nota, _ = mover_en_grilla(h, {"fila": 2, "columna": 3}, 3, 3, "MAT1002-01", cfg)
    assert "réplica" in nota and movida[3][8] == "MAT1002-X"
    p = {"paralelo": "MAT1002-01", "fila": 3, "columna": 9, "destino": 1, "columnaDestino": 4}
    v = validar_mover(h, cfg, None, p)  # se eligió la celda de la réplica
    assert (v["columna"], v["columnaReplica"]) == (3, 8)

    trabajo = trabajo_inicial(h, [["Alumno", "Asignaturas"], ["A1", "MAT1002"]], cfg, 1, True)
    entrada = cat["entradas"][0]
    movido = mover_clase(trabajo, cfg, [["Alumno", "Asignaturas"]], entrada, "MAT1002-01", 0, 1, 4)
    assert movido["grilla"][3][8] == "MAT1002-X"
    # La entrada de deshacer guarda también las celdas de la réplica (origen y destino).
    assert [(c["fila"], c["columna"]) for c in movido["pila"][-1]["celdas"]] == [(2, 3), (3, 3), (2, 8), (3, 8)]
    eliminado = eliminar_clase(trabajo, cfg, [["Alumno", "Asignaturas"]], entrada, "MAT1002-01")
    assert "(y su réplica)" in eliminado["pendientes"][0]["texto"]


# --- vigencia ---

def test_huella_config_foto():
    base = huella_config_foto(config())
    assert huella_config_foto(config(modoNormalizacion="antiguo")) == base
    v09 = huella_config_foto(config(modoNormalizacion="v09"))
    assert v09 != base
    assert huella_config_foto(config(modoNormalizacion="v09", siglasConGuion=["FIN100-14", "ABC1-2"])) != v09


# --- ningún id del modo antiguo en las salidas de "v09" ---

def test_v09_no_ve_los_ids_antiguos(v09):
    cat, foto, ctx = v09["cat"], v09["foto"], v09["ctx"]
    salidas = [
        cursos_por_alumno(MATRICULA, cat, v09["cfg"]), foto, ctx["ocupacion"],
        revisar_horas(cat, {"IER010": {"CATEDRA": 4}}),
        conflictos_del_paralelo(ctx, "FIN100-14-01"), conflictos_del_paralelo(ctx, "MAT1002-01"),
        por_que_reparto(ctx, "IER010"),
        armar_resumen(cat, ocupacion_completa(cat, foto), v09["est"], 1, True, 10, foto),
        clases_visibles(v09["h"], cat, v09["rec"], {"asignaturas": {"IER010": True, "MAT1002": True}}),
        tabla_horarios(v09["h"], cat, v09["rec"], v09["cfg"], info_salas(v09["h"], cat),
                       {"asignaturas": {"IER010": True, "MAT1002": True, "FIN100-14": True}}),
        construir_recursos(v09["h"], cat),
    ]
    texto = json.dumps(salidas, default=str, ensure_ascii=False)
    for antiguo_id in ('"IER010-"', "MAT1002-0X", "MAT1003-0X", "FIN100-1401", '"FIN100-1"', '"FIN100"', "--0"):
        assert antiguo_id not in texto
