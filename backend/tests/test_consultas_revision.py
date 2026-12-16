"""Revisión de la Sesión 13b2 (specs/escenario-consultas, «Revisión»): las unidades de cada cifra
(H1), lo que ninguna prueba detectaba en la API (H2) y las palabras de JS (H5 y H6)."""

from __future__ import annotations

import pytest

from apoyo_escenario import alterar, cliente, crear_b, importar, leer_b, planilla_b, predecir
from app.escenarios import servicio
from motor.objeto_js import PROTOTIPO

CCC = {"paralelo": "CCC3003-01", "bloqueDesde": 1}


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


def _grilla(d):
    return d["importacion"]["datos"]["horarios"]


def _con_grilla(c, h, **parametros):
    u = "/escenarios/" + importar(c, planilla_b(HorariosYSalas=h)).json()["escenarioId"]
    assert predecir(c, u, 1, **parametros).status_code == 200
    return u


def _mismo_semestre(d):
    """AAA1001 y BBB2002 en el semestre 1 de ICI: chocan en la malla en los bloques 0 y 1."""
    listas = d["importacion"]["datos"]["listas"]
    listas["semestres"] = {"AAA1001": "1", "BBB2002": "1"}
    listas["carreras"] = {"AAA1001": ["ICI"], "BBB2002": ["ICI"]}


# --- H1: las unidades, con R = 10 ---


def test_unidades_con_varias_replicas(c) -> None:
    """Las sugerencias y el análisis van en alumnos simulados; ``delta`` y ``reubicados`` de simular, no."""
    u = crear_b(c)
    assert predecir(c, u, 1, N_SIMULACIONES=10).status_code == 200
    foto = _ok(c.get(f"{u}/fotografia"))["fotografia"]["resumen"]
    r = _ok(c.post(f"{u}/sugerencias", json=CCC))
    assert r["replicas"] == 10
    con_cambio = reubicados = 0
    for s in r["sugerencias"]:
        x = _ok(c.post(f"{u}/simular", json={**CCC, "destino": s["idHasta"], "salaDestino": None, "forma": "afectados"}))
        assert x["delta"] == pytest.approx(s["deltaAlumnosConChoque"] / 10)
        assert x["reubicados"] == pytest.approx(s["reubicados"] / 10)
        assert x["deltaVentanas"] == pytest.approx(s["deltaVentanaCruda"] / 90)  # por alumno: 9 × 10 simulados
        con_cambio += x["delta"] != 0
        reubicados += x["reubicados"] != 0
    assert con_cambio and reubicados

    a = _ok(c.post(f"{u}/analisis", json={"paralelo": "CCC3003-01"}))["analisis"]
    assert a["totales"]["alumnos"] == 90
    assert a["totales"]["alumnosConChoque"] == 10 * foto["alumnosConChoque"] == 10 * a["resumenFoto"]["alumnosConChoque"]
    choques = {b["bloque"]: b["alumnosConChoque"] for b in _ok(c.post(f"{u}/choques", json={}))["bloques"]}
    assert choques[1] == a["alumnosConChoque"]


def test_el_sobrecupo_es_matricula_y_no_depende_de_las_replicas(c) -> None:
    h = leer_b("horario.json")
    h[3][17] = 50  # CCC3003-1 en S3, de 20
    u = _con_grilla(c, h, N_SIMULACIONES=10)
    assert _ok(c.get(f"{u}/diagnosticos"))["distribucion"]["sobrecupo"] == {"clases": 1, "alumnos": 30}


# --- H2: simular ---


def test_la_sala_por_defecto_es_la_primera_libre(c, url) -> None:
    """La más justa, no la de origen ni la última: AAA1001-01 está en S1 (40) y va a S3 (20)."""
    libres = [s["columna"] for s in _ok(c.get(f"{url}/salas-libres", params={"bloque": 3}))["salas"]]
    assert libres == [14, 9, 4]
    r = _ok(c.post(f"{url}/simular", json={"paralelo": "AAA1001-01", "bloqueDesde": 0, "destino": 3}))
    assert r["salaDestino"] == 14


@pytest.mark.parametrize("forma,esperado", [("repartir", 0.5), ("afectados", 1)])
def test_delta_desbalance(c, url, forma, esperado) -> None:
    pedido = {"paralelo": "AAA1001-01", "bloqueDesde": 0, "destino": 3, "forma": forma}
    r = _ok(c.post(f"{url}/simular", json=pedido))
    assert r["deltaDesbalance"] == r["despues"]["desbalance"] - r["antes"]["desbalance"] == esperado


# --- H2: choques por bloque ---


def test_choques_sin_repetir_paralelos_ni_celdas(c) -> None:
    """Un laboratorio en dos salas es un solo paralelo: no choca consigo mismo."""
    h = leer_b("horario.json")
    h[4][3:8] = ["CCC3003-1", "LABORATORIO", "EVA", "S1", 20]
    h[4][8:13] = ["CCC3003-1", "LABORATORIO", "EVA", "S2", 20]
    u = _con_grilla(c, h)
    ambas = [{"fila": 4, "columna": 3}, {"fila": 4, "columna": 8}]
    assert _ok(c.post(f"{u}/choques", json={"clases": ambas}))["bloques"] == []


def test_choques_en_orden_de_bloque_y_de_paralelo(c, url, tmp_path) -> None:
    otra = alterar(tmp_path, url, _mismo_semestre)
    clases = [{"fila": f, "columna": k} for f in (3, 2) for k in (8, 3, 8)]
    r = _ok(otra.post(f"{url}/choques", json={"clases": clases}))["bloques"]
    assert [(b["bloque"], [(m["a"], m["b"]) for m in b["malla"]]) for b in r] == [
        (0, [("AAA1001-01", "BBB2002-01")]), (1, [("AAA1001-02", "BBB2002-02")])]
    assert r == _ok(otra.post(f"{url}/choques", json={"clases": clases[::-1]}))["bloques"]


# --- H2: análisis y diagnósticos ---


def test_avisos_de_forma_en_el_analisis_y_en_los_diagnosticos(c, url, tmp_path) -> None:
    def romper(d):
        _grilla(d)[1][4] = "Otra"

    otra = alterar(tmp_path, url, romper)
    aviso = ["La sala en la columna D no tiene 'Actividad' en su segunda columna."]
    assert _ok(otra.get(f"{url}/diagnosticos"))["avisosForma"] == aviso
    a = _ok(otra.post(f"{url}/analisis", json={"paralelo": "CCC3003-01"}))["analisis"]
    assert a["advertencias"][:1] == aviso


def test_analisis_de_una_celda_que_no_es_una_clase(c, url, tmp_path) -> None:
    def cambiar(d):
        h = _grilla(d)
        h[3][20] = "CCC3003-1"  # fuera de las salas
        h.append([""] * 13 + ["CCC3003-1"] + [""] * 9)  # en una sala, en una fila sin bloque
        h[3][14] = "catedra"

    otra = alterar(tmp_path, url, cambiar)
    fila = len(leer_b("horario.json"))
    for f, k, codigo in ((3, 20, "clase_desconocida"), (fila, 13, "fila_sin_bloque")):
        _error(otra.post(f"{url}/analisis", json={"paralelo": "CCC3003-01", "fila": f, "columna": k}), codigo)
    a = _ok(otra.post(f"{url}/analisis", json={"paralelo": "CCC3003-01"}))["analisis"]
    assert a["origen"]["actividad"] == "CATEDRA"


def test_analisis_con_una_celda_invalida_busca_la_clase(c) -> None:
    """``FIN100-1401`` es un error de datos en ``"v09"``: la celda no contiene al paralelo, y no es un 500."""
    h = leer_b("horario.json")
    h[5][3] = "FIN100-1401"
    u = _con_grilla(c, h)
    a = _ok(c.post(f"{u}/analisis", json={"paralelo": "CCC3003-01", "fila": 5, "columna": 3}))["analisis"]
    assert a["idBloque"] == 1


def test_la_frase_del_reparto_cita_el_numero_real(c) -> None:
    h = [["AAA1001-100" if v == "AAA1001-2" else v for v in fila] for fila in leer_b("horario.json")]
    u = _con_grilla(c, h)
    frases = _ok(c.get(f"{u}/diagnosticos/reparto", params={"asignatura": "AAA1001"}))["diagnosticos"]
    assert frases["AAA1001-100"].startswith("-100 ") and frases["AAA1001-01"].startswith("-1 ")


def test_un_curso_de_servicio_con_mas_paralelos_no_tiene_reparto(c) -> None:
    """``MAT1000-X`` es de servicio en ``"v09"`` aunque su asignatura tenga otro paralelo que no lo es."""
    h = [["MAT1000-X" if v == "MAT1000-XX" else v for v in fila] for fila in leer_b("horario.json")]
    h[5][8:13] = ["MAT1000-2", "CATEDRA", "ANA", "S2", 20]
    u = _con_grilla(c, h)
    a = _ok(c.post(f"{u}/analisis", json={"paralelo": "MAT1000-01"}))["analisis"]
    assert (a["externo"], a["reparto"], a["diagnosticoReparto"], a["sugerencias"]) == (True, None, "", [])
    assert _ok(c.post(f"{u}/analisis", json={"paralelo": "MAT1000-02"}))["analisis"]["reparto"]


def test_el_taller_de_la_malla_llega_a_los_recursos(c, url, tmp_path) -> None:
    """Con horas de taller en MALLAS, «EVA, ANA» es EVA en cátedra, aunque la grilla no tenga TALLER."""
    def con_taller(d):
        d["importacion"]["datos"]["listas"]["horas"] = {"CCC3003": {"CATEDRA": 4, "TALLER": 2}}
        _grilla(d)[3][15] = "EVA, ANA"

    otra = alterar(tmp_path, url, con_taller)
    a = _ok(otra.post(f"{url}/analisis", json={"paralelo": "CCC3003-01"}))["analisis"]
    assert a["conTaller"] is True
    clase = next(x for x in _ok(otra.get(url))["catalogo"]["entradas"] if (x["fila"], x["columna"]) == (3, 13))
    assert clase["profesores"] == ["EVA"]


# --- H2: límites y vigencia ---


@pytest.mark.parametrize("ruta,cuerpo", [
    ("choques", {"clases": [{"fila": 1_000_001, "columna": 3}]}), ("choques", {"clases": [{"fila": 10**400, "columna": 3}]}),
    ("analisis", {"paralelo": "CCC3003-01", "fila": 3, "columna": 1_000_001}),
    ("simular", {**CCC, "destino": 3, "salaDestino": 1_000_001})])
def test_un_entero_enorme_no_llega_al_motor(c, url, ruta, cuerpo) -> None:
    assert c.post(f"{url}/{ruta}", json=cuerpo).status_code == 422


def test_un_cuerpo_ilegible_es_un_400(c, url) -> None:
    """El de FastAPI, sin repetir lo recibido: un JSON muy anidado o un entero de miles de cifras."""
    for cuerpo in ("[" * 100_000, '{"paralelo": "CCC3003-01", "bloqueDesde": ' + "9" * 5000 + "}"):
        r = c.post(f"{url}/sugerencias", content=cuerpo, headers={"content-type": "application/json"})
        assert (r.status_code, r.json()) == (400, {"detail": "There was an error parsing the body"})


def test_la_marca_es_la_fecha_de_la_fotografia(c, tmp_path, monkeypatch) -> None:
    horas = iter(f"2026-12-01T00:00:{s:02}+00:00" for s in range(60))
    monkeypatch.setattr(servicio, "_ahora", lambda: next(horas))
    u = crear_b(c)
    creado = _ok(c.get(u))["actualizado"]
    predecir(c, u, 1)
    marca = _ok(c.get(f"{u}/vigencia"))["marca"]
    assert marca > creado

    def otra_fecha(d):
        d["actualizado"] = "2027-01-01T00:00:00+00:00"

    assert _ok(alterar(tmp_path, u, otra_fecha).get(f"{u}/vigencia"))["marca"] == marca


# --- H5 y H6: palabras de JS ---


@pytest.mark.parametrize("palabra", sorted(PROTOTIPO))
def test_combinaciones_con_una_palabra_de_js(c, url, palabra) -> None:
    """Es una asignatura desconocida más: va a ``sinParalelos``, en el orden del pedido."""
    r = _ok(c.get(f"{url}/diagnosticos/combinaciones", params={"asignaturas": ["NO0000", "AAA1001", palabra, "BBB2002"]}))
    sin = _ok(c.get(f"{url}/diagnosticos/combinaciones", params={"asignaturas": ["AAA1001", "BBB2002"]}))
    assert r["combinaciones"] == {**sin["combinaciones"], "sinParalelos": ["NO0000", palabra]}


@pytest.mark.parametrize("celda", ["constructor-01", "toString-1", "__proto__-1", "constructor01"])
def test_importar_un_paralelo_con_palabra_de_js_no_deja_archivo(c, tmp_path, celda) -> None:
    h = leer_b("horario.json")
    h[3][13] = celda
    m = _error(importar(c, planilla_b(HorariosYSalas=h)), "dato_no_admitido")
    assert "N4" in m and celda in m
    assert list(tmp_path.iterdir()) == []


def test_un_error_que_no_es_de_la_planilla_no_se_disfraza(c, tmp_path, monkeypatch) -> None:
    def falla(_):
        raise TypeError("otro error")

    monkeypatch.setattr(servicio, "vista_escenario", falla)
    assert importar(c, planilla_b()).status_code == 500 and list(tmp_path.iterdir()) == []


def test_sala_con_palabra_de_js_y_las_demas(c) -> None:
    h = leer_b("horario.json")
    h[0][3] = "constructor"
    e = importar(c, planilla_b(HorariosYSalas=h)).json()
    assert [s["nombreVisible"] for s in e["salas"]] == ["constructor", "S2", "S3"]
    assert {x["columna"]: x["salaVisible"] for x in e["catalogo"]["entradas"]} == {3: "constructor", 8: "S2", 13: "S3"}
