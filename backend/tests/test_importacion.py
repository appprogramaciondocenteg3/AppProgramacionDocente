"""Importación del XLSX (Sesión 13a): el fixture inventado importacion-a y casos que bloquean.

specs/importacion/SPEC.md, criterios de aceptación 1 a 5. Solo datos inventados.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

import pytest

from app.importacion import importar_xlsx
from app.importacion.libro import texto_de_celda
from app.importacion.listas import elegir_hoja_asignaturas
from motor.catalogo import construir_catalogo
from motor.diagnosticos import horas_de_mallas
from motor.prediccion.lectura import leer_alumnos, leer_mallas
from motor.prediccion.parametros import cargar_parametros
from apoyo_importacion import PLANILLA_A, grilla_minima, planilla_minima, xlsx

# (nivel, código, hoja, celda) en el orden del informe; README de fixtures/importacion-a.
AVISOS_A = [
    ("salto_fila", "fecha_en_celda", "MALLAS", "E8"),
    ("salto_fila", "tipo_invalido", "MALLAS", "C9"),
    ("salto_fila", "fecha_en_celda", "ALUMNOS", "F5"),
    ("salto_fila", "tipo_invalido", "Asignaturas2027-1", "D5"),
    ("salto_fila", "paralelo_invalido", "CursosYProfes", "D13"),
    ("salto_fila", "fecha_en_celda", "CursosYProfes", "D14"),
    ("salto_clase", "paralelo_invalido", "HorariosYSalas", "D4"),
    ("salto_fila", "fecha_en_celda", "HorariosYSalas", "C5"),
    ("salto_clase", "actividad_desconocida", "HorariosYSalas", "E6"),
    ("salto_fila", "bloque_invalido", "HorariosYSalas", "A7"),
    ("salto_fila", "bloque_invalido", "HorariosYSalas", "C8"),
    ("salto_clase", "fecha_en_celda", "HorariosYSalas", "D10"),
    ("salto_clase", "tipo_invalido", "HorariosYSalas", "P10"),
    ("advertencia", "fecha_en_celda", "HorariosYSalas", "X20"),
    ("advertencia", "bloque_repetido", "HorariosYSalas", "C38"),
    ("salto_clase", "sala_doble", "HorariosYSalas", "D38"),
    ("advertencia", "bloque_faltante", "HorariosYSalas", ""),
    ("advertencia", "sala_sin_capacidad", "HorariosYSalas", "N1"),
    ("advertencia", "servicio_mezclado", "HorariosYSalas", "D12"),
    ("advertencia", "profesor_sin_sigla", "HorariosYSalas", "P11"),
    ("advertencia", "choque_profesor", "HorariosYSalas", "P13"),
    ("advertencia", "paralelo_sin_profesor", "HorariosYSalas", "F15"),
    ("advertencia", "fuera_de_listas", "HorariosYSalas", "N11"),
    ("advertencia", "fuera_de_listas", "HorariosYSalas", "D17"),
    ("salto_fila", "dato_faltante", "DIRECTORIO", "A4"),
    ("salto_fila", "actividad_desconocida", "ProfesoresPorActividad", "B3"),
    ("advertencia", "paralelo_sin_clases", "ProfesoresPorActividad", "A4"),
    ("salto_fila", "tipo_invalido", "AprobacionAnterior", "B5"),
]


@pytest.fixture(scope="module")
def resultado_a() -> Any:
    return importar_xlsx(PLANILLA_A.read_bytes())


def _avisos(resultado: Any) -> list[tuple[str, str, str, str]]:
    return [(a.nivel, a.codigo, a.hoja, a.celda) for a in resultado.informe.avisos]


def _tipos_permitidos(matriz: list[list[Any]]) -> bool:
    return all(v is None or isinstance(v, (str, int, float, bool)) for fila in matriz for v in fila)


# --- Criterio 1: el informe del fixture ---

def test_fixture_a_se_carga_con_los_avisos_esperados(resultado_a: Any) -> None:
    assert resultado_a.informe.cargada
    assert resultado_a.informe.errores == []
    assert _avisos(resultado_a) == AVISOS_A


def test_fixture_a_hojas_no_leidas_y_conteos(resultado_a: Any) -> None:
    d = resultado_a.informe.a_dict()
    assert d["hojasNoLeidas"] == ["Asignaturas2026-2", "PREDICCION", "Tabla horarios"]
    horarios = next(h for h in d["hojas"] if h["hoja"] == "HorariosYSalas")
    assert horarios == {"hoja": "HorariosYSalas", "filasCargadas": 33, "filasSaltadas": 3,
                        "clasesCargadas": 18, "clasesSaltadas": 5}
    assert resultado_a.resumen == {"bloques": 32, "salas": 4, "clases": 18, "paralelos": 11, "asignaturas": 9,
                                   "servicio": 1, "reservas": 1, "filasMallas": 6, "filasAlumnos": 3}


def test_aviso_trae_texto_y_mensaje(resultado_a: Any) -> None:
    aviso = next(a for a in resultado_a.informe.avisos if a.celda == "D4")
    assert aviso.texto == "FIN100-1401"
    assert "FIN100-14-NN" in aviso.mensaje and "Se saltó esa clase" in aviso.mensaje
    fecha = next(a for a in resultado_a.informe.avisos if a.celda == "C5")
    assert fecha.texto == "06-05-2026"  # día-mes-año


@pytest.mark.parametrize(("valor", "esperado"), [
    (dt.datetime(2026, 2, 3), "03-02-2026"), (dt.date(2026, 12, 1), "01-12-2026"),
    (dt.datetime(2026, 2, 3, 14, 5), "03-02-2026 14:05:00"), (dt.time(14, 5), "14:05:00"),
    (None, ""), ("2026-02-03", "2026-02-03"), (4, "4"),
])
def test_texto_de_celda(valor: Any, esperado: str) -> None:
    assert texto_de_celda(valor) == esperado


# --- Criterio 2: la grilla limpia sirve al motor ---

def test_matrices_solo_con_tipos_del_motor(resultado_a: Any) -> None:
    d = resultado_a.datos
    for m in (d.horarios, d.mallas, d.alumnos, d.asignaturas, d.cursos):
        assert _tipos_permitidos(m)


def test_clases_y_filas_saltadas_quedan_vacias(resultado_a: Any) -> None:
    g = resultado_a.datos.horarios
    assert g[3][3:8] == ["", "", "", "", ""]  # D4: FIN100-1401
    assert g[4][3:8] == ["", "", "", "", ""]  # fila 5: fecha en Bloque
    assert g[4][2] == ""
    assert g[6][3:8] == ["", "", "", "", ""]  # fila 7: «LU»
    for i in (4, 6, 7):  # filas 5, 7 y 8, saltadas enteras: sin Día ni Bloque (R4)
        assert (g[i][0], g[i][2]) == ("", ""), i
    assert g[3][0] and g[3][2]  # la fila 4 solo perdió una clase: conserva su bloque
    assert g[9][13:18] == ["", "", "", "", ""]  # P10: número en Profesores
    assert g[10][3] == "CCC3003-1"  # D38 era sala doble: queda la clase de la fila 11
    assert g[10][18:20] == ["EEE5005-1", "CATEDRA"]  # la otra sala de la fila 38 pasa a la 11
    assert not any(g[37])  # y la fila repetida queda vacía (A14, Sesión 13c)
    assert g[3][13] == "IER010-100"  # la otra clase de la fila 4 sigue
    assert g[19][23] == ""  # X20: fecha en Disponibilidad
    assert g[4][26:28] == ["C", "CARLA ROJAS"]  # el diccionario no se toca aunque la fila se salte


def test_el_motor_lee_lo_importado(resultado_a: Any) -> None:
    d = resultado_a.datos
    catalogo = construir_catalogo(d.horarios)  # solo en la prueba: la 13a no arma el catálogo
    assert "FIN100-1401" not in catalogo["paralelos"]
    assert "AAA1001-01" in catalogo["paralelos"]
    mallas = leer_mallas(d.mallas, cargar_parametros({}))
    assert list(mallas["mallas"]) == ["ICI"]
    assert len(leer_alumnos(d.alumnos, mallas["mallas"])["alumnos"]) == 3
    assert horas_de_mallas(d.mallas)["EEE5005"]["TALLER"] == 2


def test_alumnos_sin_rut(resultado_a: Any) -> None:
    assert resultado_a.datos.alumnos[0] == ["carrera", "codigo", "claves_cursando", "claves_no_aprobadas",
                                            "opt_faltantes"]
    assert all(len(f) == 5 for f in resultado_a.datos.alumnos)


# --- Criterio 3: lectura v09 ---

def test_clases_en_modo_v09(resultado_a: Any) -> None:
    por_celda = {c["celda"]: c for c in resultado_a.datos.clases}
    assert (por_celda["N3"]["paralelo"], por_celda["N3"]["asignatura"]) == ("FIN100-14-01", "FIN100-14")
    assert (por_celda["N4"]["paralelo"], por_celda["N4"]["asignatura"]) == ("IER010-100", "IER010")
    assert (por_celda["S3"]["paralelo"], por_celda["S3"]["servicio"]) == ("MAT1002-01", True)
    assert por_celda["D12"]["servicio"] is True  # MAT1002-01 sin marca: la marca es del paralelo (I3)
    assert resultado_a.datos.servicio == ["MAT1002-01"]
    assert por_celda["I3"]["replica"] is True and por_celda["D3"]["replica"] is False
    assert por_celda["S3"]["sala"] == "Sala grande"  # sala del pool: nombre de la columna Sala
    assert por_celda["D3"] == {
        "fila": 3, "columna": 4, "celda": "D3", "bloque": 0, "sala": "IBC 2-C", "texto": "AAA1001-1",
        "paralelo": "AAA1001-01", "asignatura": "AAA1001", "numero": "01", "servicio": False,
        "actividad": "CATEDRA", "profesores": "ANA PEREZ", "replica": False,
    }


def test_listas_del_semestre(resultado_a: Any) -> None:
    listas = resultado_a.datos.listas
    assert listas["hoja"] == "Asignaturas2027-1"
    # DDD4004 se saltó en Asignaturas (semestre «ANA PEREZ») y vuelve desde CursosYProfes como
    # curso de otra escuela, como en pfSumarCursosFueraDeLista_ [OBS].
    assert listas["asignaturas"] == ["AAA1001", "BBB2002", "CCC3003", "DDD4004", "EEE5005", "FIN100-14",
                                     "IER010", "MAT1002", "OTR7007"]
    assert listas["tipos"]["DDD4004"] == "OTRAS ESCUELAS"
    assert listas["tipos"]["IER010"] == "PRESTACION"
    assert listas["nombres"]["AAA1001"] == "Álgebra Inventada"  # la primera fila de la clave
    assert listas["semestres"]["AAA1001"] == "1"
    assert listas["carreras"]["OTR7007"] == ["IND", "MEC"] and listas["semestres"]["OTR7007"] == "3"
    assert listas["audiencias"]["MAT1002"] == ["ICI", "INF"]
    assert listas["paralelos"] == ["AAA1001-01", "AAA1001-02", "BBB2002-01", "BBB2002-02", "CCC3003-01",
                                   "DDD4004-01", "EEE5005-01", "FIN100-14-01", "IER010-100", "MAT1002-01",
                                   "OTR7007-01"]
    assert listas["profesoresCursos"]["BBB2002-02"] == "DANIEL SOTO"
    assert "DDD4004-01" not in listas["profesoresCursos"]
    assert listas["horas"]["AAA1001"] == {"CATEDRA": 4, "AYUDANTIA": 2, "TALLER": 0, "LABORATORIO": 0}


def test_hojas_opcionales(resultado_a: Any) -> None:
    d = resultado_a.datos
    assert d.directorio == [{"nombre": "ANA PEREZ", "correo": "ana@ejemplo.invalid", "tipo": "PLANTA"},
                            {"nombre": "BRUNO DIAZ", "correo": "bruno@ejemplo.invalid", "tipo": "AGREGADO"}]
    assert d.profesores_por_actividad == [
        {"paralelo": "AAA1001-01", "actividad": "CATEDRA", "profesor": "ANA PEREZ", "celda": "A2"},
        {"paralelo": "GGG6006-01", "actividad": "CATEDRA", "profesor": "EVA LUNA", "celda": "A4"},
    ]


def test_componente_g_se_aplica_a_la_copia(resultado_a: Any) -> None:
    d = resultado_a.datos
    i = d.mallas[0].index("prob_aprob")
    assert {f[1 - 1]: f[i] for f in d.mallas[1:]}["AAA1001"] == 0.6  # (0,5 + 0,7) / 2 con XAA1001
    assert d.aprobacion["probAprob"]["sinDato"] == ["CCC3003", "DDD4004", "EEE5005", "MAT1002"]
    j = d.asignaturas[0].index("Paralelos 2026")
    assert {f[0]: f[j] for f in d.asignaturas[1:]}["AAA1001"] == 3
    assert d.aprobacion["paralelos"]["conDato"] == 3
    assert resultado_a.informe.a_dict()["aprobacion"] == d.aprobacion


# --- Criterio 4: caso límite de V-03 ---

def test_semestre_con_nombre_de_profesor_salta_esa_fila(resultado_a: Any) -> None:
    aviso = next(a for a in resultado_a.informe.avisos if a.hoja == "Asignaturas2027-1")
    assert (aviso.codigo, aviso.celda, aviso.texto) == ("tipo_invalido", "D5", "ANA PEREZ")
    claves = [f[0] for f in resultado_a.datos.asignaturas[1:]]
    assert "DDD4004" not in claves and "EEE5005" in claves


# --- Criterio 5: errores que bloquean ---

@pytest.mark.parametrize("hoja", ["HorariosYSalas", "MALLAS", "ALUMNOS"])
def test_falta_una_hoja_obligatoria(hoja: str) -> None:
    r = importar_xlsx(planilla_minima(**{hoja: None}))
    assert r.datos is None and not r.informe.cargada
    assert [(e.codigo, e.hoja, e.texto) for e in r.informe.errores] == [("hoja_faltante", hoja, "")]
    assert f"«{hoja}»" in r.informe.errores[0].mensaje


def test_faltan_encabezados_se_informan_todos() -> None:
    grilla = grilla_minima()
    grilla[1][2] = "Hora"
    mallas = [["Clave", "Cr."], ["AAA1001", 4]]
    r = importar_xlsx(planilla_minima(HorariosYSalas=grilla, MALLAS=mallas))
    assert r.datos is None
    errores = [(e.codigo, e.hoja, e.celda, e.texto) for e in r.informe.errores]
    assert errores[0] == ("encabezado_faltante", "HorariosYSalas", "C2", "")  # no se leyó ningún valor
    nombres = ["Pre-requisitos", "Semestre", "Homologaciones", "SeDicta?", "Se Dicta Homologable?", "Carrera",
               "prob_aprob"]
    assert [e.mensaje for e in r.informe.errores[1:]] == [
        f"La hoja «MALLAS» no tiene la columna «{n}» en la fila 1." for n in nombres]
    assert all(e[3] == "" for e in errores)


def test_sin_salas_bloquea() -> None:
    grilla = grilla_minima()
    grilla[1][3] = "Asignatura"
    r = importar_xlsx(planilla_minima(HorariosYSalas=grilla))
    assert [(e.codigo, e.celda, e.texto) for e in r.informe.errores] == [("encabezado_faltante", "D2", "")]


def test_archivo_que_no_es_xlsx() -> None:
    r = importar_xlsx(b"rut,asignaturas\n1,AAA1001\n")
    assert [e.codigo for e in r.informe.errores] == ["archivo_ilegible"]


def test_siglas_con_guion_mal_escritas() -> None:
    r = importar_xlsx(planilla_minima(), siglas_con_guion=("FIN100",))
    assert [e.codigo for e in r.informe.errores] == ["siglas_con_guion_invalida"]


def test_hojas_por_nombre_sin_mayusculas_ni_espacios() -> None:
    hojas = {" horariosysalas ": grilla_minima({(3, 0): ["AAA1001-1", "CATEDRA", ""]}),
             "Mallas": [["Clave", "Cr.", "Pre-requisitos", "Semestre", "Homologaciones", "SeDicta?",
                         "Se Dicta Homologable?", "Carrera", "prob_aprob"]],
             "alumnos": [["carrera", "codigo", "claves_cursando", "claves_no_aprobadas", "opt_faltantes"]]}
    r = importar_xlsx(xlsx(hojas))
    assert r.informe.cargada and len(r.datos.clases) == 1


# --- Otras reglas ---

def test_siglas_con_guion_como_parametro() -> None:
    grilla = grilla_minima({(3, 0): ["ABC10-2-01", "CATEDRA", ""], (4, 0): ["ABC10-201", "CATEDRA", ""]})
    r = importar_xlsx(planilla_minima(HorariosYSalas=grilla), siglas_con_guion=("ABC10-2",))
    assert [(c["paralelo"], c["asignatura"]) for c in r.datos.clases] == [("ABC10-2-01", "ABC10-2")]
    assert [(a.codigo, a.celda) for a in r.informe.avisos if a.nivel == "salto_clase"] == [("paralelo_invalido", "D4")]


def test_replica_sin_sala_se_avisa() -> None:
    r = importar_xlsx(planilla_minima())
    avisos = [a for a in r.informe.avisos if a.codigo == "replica_sin_sala"]
    assert len(avisos) == 1 and "IBC 2-B" in avisos[0].mensaje


def test_sin_hojas_de_listas_se_avisa() -> None:
    r = importar_xlsx(planilla_minima())
    assert [(a.codigo, a.hoja) for a in r.informe.avisos if a.codigo == "sin_hoja"] == [
        ("sin_hoja", "Asignaturas"), ("sin_hoja", "CursosYProfes")]
    assert r.datos.listas["asignaturas"] == [] and r.datos.listas["paralelos"] == []


def test_curso_numerico_o_booleano_es_tipo_invalido() -> None:
    grilla = grilla_minima({(3, 0): [1234567, "CATEDRA", ""], (4, 0): ["AAA1001-1", True, ""],
                            (5, 0): ["AAA1001-1", "CATEDRA", "", dt.time(8, 30)]})
    r = importar_xlsx(planilla_minima(HorariosYSalas=grilla))
    assert [(a.codigo, a.celda) for a in r.informe.avisos if a.nivel == "salto_clase"] == [
        ("tipo_invalido", "D3"), ("tipo_invalido", "E4"), ("fecha_en_celda", "G5")]
    assert r.datos.clases == []


def test_fecha_en_sala_sin_clase_se_vacia_con_aviso() -> None:
    grilla = grilla_minima({(3, 1): ["", dt.datetime(2026, 1, 2)]})
    r = importar_xlsx(planilla_minima(HorariosYSalas=grilla))
    assert [(a.nivel, a.codigo, a.celda) for a in r.informe.avisos if a.codigo == "fecha_en_celda"] == [
        ("advertencia", "fecha_en_celda", "J3")]
    assert r.datos.horarios[2][9] == ""


def test_dos_profesores_con_taller_no_chocan_entre_si() -> None:
    # Con taller, «A, B» es A en cátedra y B en taller (R-PRO-02): A y B no chocan entre ellos.
    grilla = grilla_minima({(3, 0): ["AAA1001-1", "CATEDRA", "ANA, BETO"], (3, 1): ["AAA1001-1", "TALLER", "ANA, BETO"],
                            (4, 0): ["BBB2002-1", "CATEDRA", "BETO"], (4, 1): ["CCC3003-1", "CATEDRA", "BETO"]})
    r = importar_xlsx(planilla_minima(HorariosYSalas=grilla))
    choques = [(a.celda, a.texto) for a in r.informe.avisos if a.codigo == "choque_profesor"]
    assert choques == [("K4", "BETO")]


def test_elegir_hoja_asignaturas() -> None:
    assert elegir_hoja_asignaturas(["Asignaturas2026-2", "Asignaturas 2027-1", "Otra"]) == "Asignaturas 2027-1"
    assert elegir_hoja_asignaturas(["Asignaturas2027-1", "Asignaturas 2027-1"]) == "Asignaturas2027-1"
    assert elegir_hoja_asignaturas(["asignaturas2027-1", "Asignaturas2027-10", "MALLAS"]) == ""


def test_fila_vacia_no_avisa_y_texto_suelto_no_es_error() -> None:
    grilla = grilla_minima({(3, 0): ["ABC12", "CATEDRA", ""]})
    grilla.append(["", "", ""])
    r = importar_xlsx(planilla_minima(HorariosYSalas=grilla))
    assert [a.codigo for a in r.informe.avisos if a.hoja == "HorariosYSalas"] == ["replica_sin_sala", "sin_diccionario"]
