"""Los diagnósticos del escenario por HTTP (Sesión 13b2, specs/escenario-consultas)."""

from __future__ import annotations

import pytest

from apoyo_escenario import alterar, b_antiguo, cliente, crear_b, importar, predecir
from apoyo_importacion import PLANILLA_A


@pytest.fixture
def c(tmp_path):
    return cliente(tmp_path)


@pytest.fixture
def url(c):
    u = crear_b(c)
    assert predecir(c, u, 1).status_code == 200
    return u


def _ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def _error(r, codigo):
    assert (r.status_code, r.json().get("codigo")) == (422, codigo), r.text
    return r.json()["mensaje"]


def _con_malla(d):
    """AAA1001 y BBB2002 en el semestre 1 de ICI y CCC3003 en el 1 de ICD: chocan en Lu 1-2 y Lu 3-4."""
    listas = d["importacion"]["datos"]["listas"]
    listas["semestres"] = {"AAA1001": "1", "BBB2002": "1", "CCC3003": "1"}
    listas["carreras"] = {"AAA1001": ["ICI", "ICD"], "BBB2002": ["ICI"], "CCC3003": ["ICD"]}


def test_combinaciones_del_escenario_b(tmp_path, esperado) -> None:
    c, url = b_antiguo(tmp_path)  # G-12, en el modo antiguo de las ventanas (Sesión 13g)
    g = esperado("G-12")
    for asignaturas, resultado in zip(g["entradas"]["combinaciones"], g["resultado"]["combinaciones"], strict=True):
        r = _ok(c.get(f"{url}/diagnosticos/combinaciones", params={"asignaturas": asignaturas}))
        assert r["combinaciones"].pop("sinCarreraComun") is False  # Sesión 13e; B no tiene carreras
        assert r["combinaciones"] == resultado
        repetida = _ok(c.get(f"{url}/diagnosticos/combinaciones", params={"asignaturas": [*asignaturas, asignaturas[0]]}))
        repetida["combinaciones"].pop("sinCarreraComun")
        assert repetida == r


def test_combinaciones_sin_prediccion_y_con_errores(c) -> None:
    ruta = f"{crear_b(c)}/diagnosticos/combinaciones"
    assert _ok(c.get(ruta, params={"asignaturas": ["AAA1001", "NO0000"]}))["combinaciones"]["sinParalelos"] == ["NO0000"]
    _error(c.get(ruta, params={"asignaturas": ["AAA1001", "AAA1001"]}), "pocas_asignaturas")
    assert c.get(ruta).status_code == 422


def test_generales_de_la_planilla_a(c) -> None:
    u = "/escenarios/" + importar(c, PLANILLA_A.read_bytes()).json()["escenarioId"]
    sin = _ok(c.get(f"{u}/diagnosticos"))
    assert (sin["replicas"], sin["filtro"]["sinParalelo"]) == (None, None)
    assert c.post(f"{u}/prediccion", json={"version": 1}).status_code == 200
    d = _ok(c.get(f"{u}/diagnosticos"))

    (ana,) = d["profesores"]  # V-07: dos clases a la vez es duro
    assert (ana["nombre"], ana["bloqueado"], ana["dobles"][0]["codigo"], ana["dobles"][0]["tipo"]) == (
        "ANA PEREZ", True, "ocupado", "duro")
    assert {g["texto"]: g["tipo"] for g in d["fuera"]["grupos"]} == {
        "ZZZ9999-1": "Asignaturas que no están en Asignaturas2027-1",
        "AAA1001-3": "Paralelos que no están en CursosYProfes"}
    assert d["fuera"]["reservas"] == [{"fila": 11, "columna": 13, "bloque": 9, "sala": "LAB 1",
                                       "texto": "RESERVADO DECANATO"}]
    horas = {h["paralelo"]: h for h in d["horas"]}
    assert horas["BBB2002-02"]["sinHorario"] and horas["AAA1001-02"]["texto"] == "cátedra 2/4 · ayudantía 0/2"
    assert d["paralelosSinClases"] == ["BBB2002-02", "OTR7007-01"]
    f = d["filtro"]
    assert (f["hoja"], f["asignaturas"], f["dudosos"]) == (
        "Asignaturas2027-1", 8, [{"curso": "AAA1001", "paralelos": ["AAA1001-03"]}])
    assert f["sinParalelo"] == [{"curso": "OTR7007", "pedidos": 0, "paralelosFuera": []}]
    # EEE5005-01 venía en la segunda fila de Ma 3-4: IBC 2-C ya la ocupa CCC3003-01 (A14, Sesión 13c)
    assert d["salasPropias"]["sugerencias"] == []
    assert d["distribucion"]["sobrecupo"] == {"clases": 0, "alumnos": 0} and d["avisosForma"] == []


def test_sin_lista_del_semestre_no_hay_filtro(c, url) -> None:
    assert _ok(c.get(f"{url}/diagnosticos"))["filtro"] is None


def test_solicitudes_a3_por_bloque(c, url, tmp_path) -> None:
    def pedir(d):
        h = d["importacion"]["datos"]["horarios"]
        h[2][6] = h[2][11] = "A3*"

    (b,) = _ok(alterar(tmp_path, url, pedir).get(f"{url}/diagnosticos"))["a3"]
    assert (b["bloque"], [x["paralelo"] for x in b["clases"]]) == (0, ["AAA1001-01", "BBB2002-01"])


def test_choques_de_malla(c, url, tmp_path) -> None:
    otra = alterar(tmp_path, url, _con_malla)
    malla = _ok(otra.get(f"{url}/diagnosticos"))["malla"]
    pares = {(x["a"], x["b"]): x for x in malla}
    assert set(pares) == {("AAA1001-01", "BBB2002-01"), ("AAA1001-02", "BBB2002-02"), ("AAA1001-02", "CCC3003-01")}
    assert pares["AAA1001-01", "BBB2002-01"]["combinaciones"] == {"sinChoque": 2, "total": 4}  # G-12
    sin_alternativa = pares["AAA1001-02", "CCC3003-01"]
    assert (sin_alternativa["sinAlternativa"], sin_alternativa["combinaciones"]) == (True, None)
    assert malla[0] == sin_alternativa
    icd = _ok(otra.get(f"{url}/diagnosticos", params={"carreras": ["ICD"]}))["malla"]
    assert icd == [sin_alternativa]

    r = _ok(otra.get(f"{url}/diagnosticos/malla", params={"a": "CCC3003-01", "b": "AAA1001-02"}))
    assert r["choque"]["a"] == "AAA1001-02" and r["texto"] and isinstance(r["resaltados"], list)
    _error(otra.get(f"{url}/diagnosticos/malla", params={"a": "AAA1001-01", "b": "CCC3003-01"}), "sin_choque_de_malla")
    _error(otra.get(f"{url}/diagnosticos/malla", params={"a": "AAA1001-01", "b": "x"}), "paralelo_desconocido")


def test_reparto(c, url) -> None:
    r = _ok(c.get(f"{url}/diagnosticos/reparto", params={"asignatura": "AAA1001"}))
    assert [(f["paralelo"], f["numero"], f["alumnos"]) for f in r["reparto"]["filas"]] == [
        ("AAA1001-01", "1", 3), ("AAA1001-02", "2", 4)]
    assert set(r["diagnosticos"]) == {"AAA1001-01", "AAA1001-02"}
    uno = _ok(c.get(f"{url}/diagnosticos/reparto", params={"asignatura": "CCC3003"}))
    assert (uno["reparto"], uno["diagnosticos"]) == (None, {})
    for mala in ("NO0000", "constructor"):
        _error(c.get(f"{url}/diagnosticos/reparto", params={"asignatura": mala}), "asignatura_desconocida")
