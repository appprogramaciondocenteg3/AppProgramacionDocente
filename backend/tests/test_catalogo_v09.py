"""Modo "v09" de la normalización (Sesión RC1, regla confirmada V-09). HANDOFF §10 B-01…B-03.

Casos calculados a mano en specs/normalizacion-corregida/SPEC.md. No son pruebas de paridad:
la paridad del modo antiguo sigue en test_catalogo.py (G-03, runTestsPF, Node) y aquí solo se
comprueba que el modo por defecto no cambió.
"""

import pytest

from motor.catalogo import (
    MODOS_NORMALIZACION,
    SIGLAS_CON_GUION,
    LecturaParalelo,
    ParaleloInvalido,
    curso_desde_paralelo,
    es_externo,
    leer_paralelo,
    normalizar_curso,
    normalizar_paralelo,
)

# celda → (antiguo: id, asignatura, servicio) y ("v09": id, asignatura, servicio)
CASOS = [
    ("FIN100-14-01", ("FIN100-14-01", "FIN100-14", False), ("FIN100-14-01", "FIN100-14", False)),
    ("FIN100-14-6", ("FIN100-14-06", "FIN100-14", False), ("FIN100-14-06", "FIN100-14", False)),
    ("IER010-100", ("IER010-100", "IER010-", False), ("IER010-100", "IER010", False)),  # B-02
    ("MAT1002-X", ("MAT1002-0X", "MAT1002", False), ("MAT1002-01", "MAT1002", True)),  # B-03
    ("MAT1002-x", ("MAT1002-0x", "MAT1002", False), ("MAT1002-01", "MAT1002", True)),  # [PROP] I1
    ("MAT1002-XX", ("MAT1002-XX", "MAT1002", True), ("MAT1002-XX", "MAT1002", True)),
    ("ICI1241-1", ("ICI1241-01", "ICI1241", False), ("ICI1241-01", "ICI1241", False)),
    ("ICI124101", ("ICI1241-01", "ICI1241", False), ("ICI1241-01", "ICI1241", False)),
    ("ICI1241-01", ("ICI1241-01", "ICI1241", False), ("ICI1241-01", "ICI1241", False)),
    ("FIN100-1", ("FIN100-01", "FIN100", False), ("FIN100-01", "FIN100", False)),
    (" FIN100-14 - 3 ", ("FIN100-14-03", "FIN100-14", False), ("FIN100-14-03", "FIN100-14", False)),
    # fuera de B-01…B-03 se conserva la lectura antigua (pregunta I4)
    ("ICI1241-", ("ICI1241", "ICI1", False), ("ICI1241", "ICI1", False)),
    ("-123456", ("-123456", "-123", False), ("-123456", "-123", False)),
]

IGNORADAS = ["", "   ", "ABC12", "CLAVE PROTEGIDA", None]

# B-01: errores de datos en "v09"; (celda, id antiguo, asignatura antigua)
ERRORES = [
    ("FIN100-1401", "FIN100-1401", "FIN100-1"),  # [CONF Ignacio 2026-12-14]
    ("FIN100-14", "FIN100-14", "FIN100"),  # falta el paralelo [PROP] I2
    ("FIN100-14-", "FIN100-14", "FIN100"),
    ("FIN100-140", "FIN100-140", "FIN100-"),  # [PROP] I2
    (" FIN100 - 1401 ", "FIN100-1401", "FIN100-1"),
]


@pytest.mark.parametrize(("celda", "antiguo", "v09"), CASOS)
def test_paralelos_tabla(celda, antiguo, v09):
    pa = normalizar_paralelo(celda)
    assert (pa, curso_desde_paralelo(pa), es_externo(pa)) == antiguo
    assert normalizar_paralelo(celda, "antiguo") == pa
    lectura = leer_paralelo(celda)
    assert (lectura.id, lectura.asignatura, lectura.servicio) == v09
    pv = normalizar_paralelo(celda, "v09")
    assert pv == lectura.id
    assert curso_desde_paralelo(pv, "v09") == lectura.asignatura
    servicio = {pv} if lectura.servicio else set()
    assert es_externo(pv, "v09", servicio) == lectura.servicio


def test_lectura_completa():
    assert leer_paralelo("MAT1002-X") == LecturaParalelo("MAT1002-01", "MAT1002", "01", True)
    assert leer_paralelo("IER010-100") == LecturaParalelo("IER010-100", "IER010", "100", False)
    assert leer_paralelo("FIN100-14-01") == LecturaParalelo("FIN100-14-01", "FIN100-14", "01", False)


@pytest.mark.parametrize("celda", IGNORADAS)
def test_celdas_ignoradas(celda):
    assert leer_paralelo(celda) is None
    assert normalizar_paralelo(celda, "v09") is None


@pytest.mark.parametrize(("celda", "id_antiguo", "asig_antigua"), ERRORES)
def test_errores_de_datos(celda, id_antiguo, asig_antigua):
    p = normalizar_paralelo(celda)
    assert (p, curso_desde_paralelo(p)) == (id_antiguo, asig_antigua)
    with pytest.raises(ParaleloInvalido) as e:
        leer_paralelo(celda)
    assert e.value.texto == celda.strip()
    assert "FIN100-14-NN" in e.value.motivo
    assert isinstance(e.value, ValueError)
    with pytest.raises(ParaleloInvalido):
        normalizar_paralelo(celda, "v09")


def test_sin_lista_no_hay_error():
    assert leer_paralelo("FIN100-1401", ()) == LecturaParalelo("FIN100-1401", "FIN100", "1401", False)
    assert normalizar_paralelo("FIN100-14", "v09", []) == "FIN100-14"
    assert normalizar_curso("FIN100-14", {}, modo="v09", siglas_con_guion=()) == "FIN100"


def test_otra_lista():
    siglas = ("ABC10-2",)
    assert leer_paralelo("ABC10-2-03", siglas).asignatura == "ABC10-2"
    with pytest.raises(ParaleloInvalido):
        leer_paralelo("ABC10-203", siglas)
    # con otra lista, FIN100-1401 deja de ser error
    assert leer_paralelo("FIN100-1401", siglas).id == "FIN100-1401"


def test_servicio_solo_en_v09():
    assert es_externo("MAT1002-01", "v09", {"MAT1002-01"})
    assert not es_externo("MAT1002-01", "v09")
    assert not es_externo("MAT1002-01", "antiguo", {"MAT1002-01"})
    assert not es_externo("MAT1002-01", servicio={"MAT1002-01"})
    assert es_externo("MAT1002-XX", "v09") and es_externo("mat1002-xx", "v09")
    assert not es_externo("MAT1002-02", "v09", {"MAT1002-01"})


def test_servicio_como_texto():
    """Revisión RC1, H3: un texto en ``servicio`` no se compara por subcadena."""
    with pytest.raises(ValueError, match="conjunto de ids"):
        es_externo("MAT", "v09", "MAT1002-01")
    assert not es_externo("MAT", "antiguo", "MAT1002-01")  # el modo antiguo ignora servicio


@pytest.mark.parametrize(("celda", "id_v09", "asig_antigua", "asig_v09"), [
    ("ABC123-1234", "ABC123-1234", "ABC123-1", "ABC123"),
    ("MAT1002-XXX", "MAT1002-XXX", "MAT1002-", "MAT1002"),
])
def test_paralelo_largo_ultimo_guion(celda, id_v09, asig_antigua, asig_v09):
    """Revisión RC1, H5: [PROP] 2 del SPEC, el último guion separa el paralelo de cualquier largo."""
    assert curso_desde_paralelo(normalizar_paralelo(celda)) == asig_antigua
    lectura = leer_paralelo(celda)
    assert (lectura.id, lectura.asignatura, lectura.servicio) == (id_v09, asig_v09, False)


# sigla de matrícula → (antiguo sin corregir, antiguo corrigiendo, "v09"); catálogo {FIN100-14}
SIGLAS = [
    ("FIN100-14", "FIN100", "FIN100-14", "FIN100-14"),
    ("FIN100-14-01", "FIN100", "FIN100", "FIN100-14"),
    (" FIN100-14 -01", "FIN100", "FIN100", "FIN100-14"),
    ("IER010-100", "IER010", "IER010", "IER010"),
    ("ICI124101", "ICI1241", "ICI1241", "ICI1241"),
    ("FIN100", "FIN100", "FIN100", "FIN100"),
    ("", "", "", ""),
]


@pytest.mark.parametrize(("sigla", "sin", "con", "v09"), SIGLAS)
def test_siglas_de_matricula(sigla, sin, con, v09):
    cat = {"FIN100-14": True}
    assert normalizar_curso(sigla, cat) == sin
    assert normalizar_curso(sigla, cat, True) == con
    assert normalizar_curso(sigla, cat, False, "antiguo") == sin
    assert normalizar_curso(sigla, cat, False, "v09") == v09
    assert normalizar_curso(sigla, cat, True, "v09") == v09
    assert normalizar_curso(sigla, None, False, "v09") == v09  # no depende del catálogo


@pytest.mark.parametrize("sigla", ["FIN100-1401", "FIN100-140"])
def test_sigla_de_matricula_con_error(sigla):
    assert normalizar_curso(sigla, {"FIN100-14": True}) == "FIN100"
    with pytest.raises(ParaleloInvalido):
        normalizar_curso(sigla, {"FIN100-14": True}, True, "v09")


def test_modo_desconocido():
    assert MODOS_NORMALIZACION == ("antiguo", "v09")
    for modo in ("V09", "nuevo", ""):
        with pytest.raises(ValueError, match="modo desconocido"):
            normalizar_paralelo("ICI1241-01", modo)
        with pytest.raises(ValueError, match="modo desconocido"):
            curso_desde_paralelo("ICI1241-01", modo)
        with pytest.raises(ValueError, match="modo desconocido"):
            es_externo("ICI1241-XX", modo)
        with pytest.raises(ValueError, match="modo desconocido"):
            normalizar_curso("", {}, False, modo)


@pytest.mark.parametrize("siglas", [("FIN10014",), ("-14",), ("FIN100-",), "FIN100-14"])
def test_lista_mal_escrita(siglas):
    with pytest.raises(ValueError):
        leer_paralelo("ICI1241-01", siglas)


def test_lista_por_defecto():
    assert SIGLAS_CON_GUION == ("FIN100-14",)


def test_g03_igual_con_modo_antiguo_explicito(esperado):
    """El modo antiguo explícito da lo mismo que sin modo (G-03 no cambia)."""
    caso = esperado("G-03")
    for r in caso["resultado"]["paralelos"]:
        p = normalizar_paralelo(r["entrada"], "antiguo")
        assert p == r["paralelo"], r["entrada"]
        assert (None if p is None else curso_desde_paralelo(p, "antiguo")) == r["asignatura"]
    token = caso["resultado"]["token"]
    asignaturas = caso["entradas"]["setAsignaturas"]
    assert normalizar_curso(token["entrada"], asignaturas, False, "antiguo") == token["sinCorregir"]
    assert normalizar_curso(token["entrada"], asignaturas, True, "antiguo") == token["corregido"]
    # y en "v09" la sigla de B-01 queda en su asignatura, sin depender de corregir
    assert normalizar_curso(token["entrada"], asignaturas, False, "v09") == token["corregido"]
