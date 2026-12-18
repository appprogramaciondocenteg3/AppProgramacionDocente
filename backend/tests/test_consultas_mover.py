"""Las consultas para mover y agregar (Sesión 13e2, specs/consultas-mover), por HTTP y con datos inventados.

Un bloque de pruebas por punto de la ficha (1 a 4). Todas son de solo lectura: ninguna sube la versión.
"""

from __future__ import annotations

import pytest

from apoyo_escenario import cliente, crear_b, importar, predecir
from apoyo_importacion import PLANILLA_A
from app.escenarios.almacen import Almacen
from app.escenarios.consultas import contexto_vigente
from motor.cambios import estimar_agregar

CCC = {"paralelo": "CCC3003-01", "bloqueDesde": 1}
# AAA1001-01 de Lu 1-2 a Lu 5-6, en la sala de CCC3003-01 de ese bloque: al repartir, cuatro alumnos
# simulados cambian de paralelo.
REPARTE = {"paralelo": "AAA1001-01", "bloqueDesde": 0, "destino": 2, "salaDestino": 14}


@pytest.fixture
def c(tmp_path):
    return cliente(tmp_path)


@pytest.fixture
def url(c):
    u = crear_b(c)
    assert predecir(c, u, 1).status_code == 200
    return u


@pytest.fixture
def url_a(c):
    u = "/escenarios/" + importar(c, PLANILLA_A.read_bytes()).json()["escenarioId"]
    assert c.post(f"{u}/prediccion", json={"version": 1}).status_code == 200
    return u


def _ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def _error(r, estado, codigo):
    assert (r.status_code, r.json().get("codigo")) == (estado, codigo), r.text
    return r.json()["mensaje"]


# --- 1. Alumnos con choque que quedarían en cada destino ---


@pytest.mark.parametrize("reubicar", [True, False])
def test_1_quedarian_ya_sumado(c, url, reubicar) -> None:
    e = _ok(c.get(url))
    r = _ok(c.post(f"{url}/sugerencias", json={**CCC, "reubicar": reubicar}))
    # Alumnos simulados: con R = 1, el resumen de la fotografía (dividido por R) da la misma cifra.
    assert r["alumnosConChoqueAhora"] == e["fotografia"]["resumen"]["alumnosConChoque"] * r["replicas"] == 1
    assert r["sugerencias"]
    for s in r["sugerencias"]:
        assert s["alumnosConChoqueDespues"] == r["alumnosConChoqueAhora"] + s["deltaAlumnosConChoque"]
    # El ejemplo de escenario-consultas: a Ma 5-6 no queda nadie con choque.
    assert [(s["hacia"], s["alumnosConChoqueDespues"]) for s in r["sugerencias"][:1]] == [("Ma 5 - 6", 0)]


def test_1_quedarian_es_lo_que_da_mover_solo_a_los_afectados(c, url) -> None:
    """Sin reubicar, el estimado es exacto: es lo que da ``/simular`` con «afectados» (÷ R = 1)."""
    r = _ok(c.post(f"{url}/sugerencias", json={**CCC, "reubicar": False}))
    for s in r["sugerencias"][:5]:
        v = _ok(c.post(f"{url}/simular", json={**CCC, "destino": s["idHasta"], "forma": "afectados",
                                               "reubicar": False}))
        assert s["alumnosConChoqueDespues"] / r["replicas"] == v["despues"]["alumnosConChoque"]


def test_1_campos_anteriores_iguales(c, url) -> None:
    r = _ok(c.post(f"{url}/sugerencias", json=CCC))
    assert list(r) == ["escenarioId", "version", "replicas", "externo", "sugerencias", "alumnosConChoqueAhora"]
    assert all(list(s)[-1] == "alumnosConChoqueDespues" for s in r["sugerencias"])  # solo se agrega al final


def test_1_curso_de_servicio_sin_destinos(c, url) -> None:
    r = _ok(c.post(f"{url}/sugerencias", json={"paralelo": "MAT1000-XX", "bloqueDesde": 7}))
    assert (r["externo"], r["sugerencias"], r["alumnosConChoqueAhora"]) == (True, [], 1)


# --- 2. Alumnos en común ---


def test_2_en_comun_a_mano(c, url) -> None:
    # B: CCC3003 la toman los alumnos 2, 3, 4 y 7 (fixtures/escenario-b/prediccion.json). En la fotografía,
    # 2 va a AAA1001-02 y BBB2002-01, 3 a AAA1001-01 y 4 a BBB2002-01; 7 no lleva otra.
    r = _ok(c.get(f"{url}/alumnos-en-comun", params={"paralelo": "CCC3003-01"}))
    assert (r["replicas"], r["paralelo"]) == (1, "CCC3003-01")
    assert r["comunes"] == [{"paralelo": "AAA1001-01", "alumnos": 1}, {"paralelo": "BBB2002-01", "alumnos": 2},
                            {"paralelo": "AAA1001-02", "alumnos": 1}]  # el orden de catalogo.paralelos


def test_2_en_comun_es_simetrico_y_sale_de_la_fotografia(c, url, tmp_path) -> None:
    e = Almacen(tmp_path).obtener(url.rsplit("/", 1)[1])
    foto = contexto_vigente(e)["fotografia"]
    for p in e.catalogo["paralelos"]:
        r = _ok(c.get(f"{url}/alumnos-en-comun", params={"paralelo": p}))
        for x in r["comunes"]:
            assert x["alumnos"] == sum(1 for ps in foto if p in ps and x["paralelo"] in ps)
            otro = _ok(c.get(f"{url}/alumnos-en-comun", params={"paralelo": x["paralelo"]}))
            assert {"paralelo": p, "alumnos": x["alumnos"]} in otro["comunes"]


def test_2_en_comun_errores(c, url, url_a) -> None:
    _error(c.get(f"{url}/alumnos-en-comun", params={"paralelo": "ZZZ9999-01"}), 422, "paralelo_desconocido")
    _error(c.get(f"{url_a}/alumnos-en-comun", params={"paralelo": "AAA1001-03"}), 422, "paralelo_excluido")
    assert c.get(f"{url}/alumnos-en-comun").status_code == 422  # falta el paralelo (FastAPI)
    u = crear_b(c)
    _error(c.get(f"{u}/alumnos-en-comun", params={"paralelo": "CCC3003-01"}), 409, "sin_fotografia")


# --- 3. /simular: cuántos cambian de paralelo y diferencia de choques ---
# ``reubicados`` no cambia: sigue null con «repartir» (specs/escenario-consultas); la cifra va en
# ``cambianDeParalelo``.


def test_3_repartir_reubicados_es_lo_que_guarda_mover(c, url) -> None:
    antes = _ok(c.get(url))
    s = _ok(c.post(f"{url}/simular", json=REPARTE))
    assert (s["forma"], s["reubicados"], s["cambianDeParalelo"]) == ("repartir", None, 4)  # ÷ R (= 1)
    assert s["deltaChoques"] == s["despues"]["choques"] - s["antes"]["choques"]
    assert s["delta"] == s["despues"]["alumnosConChoque"] - s["antes"]["alumnosConChoque"]
    assert s["antes"] == antes["fotografia"]["resumen"]
    v = _ok(c.post(f"{url}/cambios", json={"version": antes["version"], "cambio": {"tipo": "mover", **REPARTE}}))
    assert v["fotografia"]["resumen"] == s["despues"]
    pendiente = _ok(c.get(url))["edicion"]["pendientes"][-1]
    assert pendiente["reubicados"] == s["cambianDeParalelo"] * s["antes"]["replicas"]  # el Cambio: alumnos simulados


def test_3_repartir_sin_cambios_da_cero(c, url) -> None:
    s = _ok(c.post(f"{url}/simular", json={**CCC, "destino": 9}))
    assert (s["reubicados"], s["cambianDeParalelo"], s["delta"], s["deltaChoques"]) == (None, 0, -1, -1)


def test_3_afectados_conserva_reubicados(c, url) -> None:
    s = _ok(c.post(f"{url}/simular", json={**CCC, "destino": 9, "forma": "afectados"}))
    assert (s["reubicados"], s["cambianDeParalelo"]) == (0, None)
    assert s["deltaChoques"] == s["despues"]["choques"] - s["antes"]["choques"] == -1
    claves = ["escenarioId", "version", "forma", "antes", "despues", "delta", "deltaVentanas", "deltaDesbalance",
              "reubicados", "salaDestino", "segundos", "bloqueado", "motivo", "salasDestino", "deltaChoques",
              "cambianDeParalelo"]
    assert list(s) == claves  # solo se agrega al final


# --- 4. Estimación por bloque de agregar ---


def test_4_estimacion_por_bloque(c, url, tmp_path) -> None:
    r = _ok(c.get(f"{url}/agregar/estimacion", params={"paralelo": "CCC3003-01"}))
    assert (r["replicas"], r["paralelo"], r["existente"]) == (1, "CCC3003-01", True)
    ids = [b["bloque"] for b in r["bloques"]]
    assert 1 not in ids and 28 not in ids  # donde ya tiene clase
    assert len(ids) == 33  # la grilla de B tiene los 35 bloques
    # Lu 1-2 (AAA1001-01 y BBB2002-01): los alumnos 3 y 4 pasarían a tener choque; el 2 ya lo tiene (Lu 3-4).
    assert r["bloques"][0] == {"bloque": 0, "alumnos": 2}
    e = Almacen(tmp_path).obtener(url.rsplit("/", 1)[1])
    ctx = contexto_vigente(e)
    assert r["bloques"] == [{"bloque": b, "alumnos": estimar_agregar(ctx, "CCC3003-01", b, 1)} for b in ids]


def test_4_estimacion_coincide_con_simular_agregar(c, url) -> None:
    """Agregar una ayudantía a CCC3003-01 en Mi 1-2 no cambia a nadie más: el estimado es el simulado."""
    r = _ok(c.get(f"{url}/agregar/estimacion", params={"paralelo": "CCC3003-01"}))
    est = next(b["alumnos"] for b in r["bloques"] if b["bloque"] == 14)
    s = _ok(c.post(f"{url}/agregar/simular", json={"paralelo": "CCC3003-1", "actividad": "AYUDANTIA",
                                                     "destino": 14}))
    assert est == s["delta"] == 1


def test_4_sin_horario_o_sin_inscritos(c, url_a) -> None:
    # BBB2002-02 está en CursosYProfes pero no en la grilla (candidatos de R-ASG-02): no se estima.
    r = _ok(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "BBB2002-02"}))
    assert (r["existente"], r["bloques"]) == (False, None)


def test_4_errores(c, url_a) -> None:
    _error(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "AAA1001-03"}), 422, "paralelo_excluido")
    u = crear_b(c)
    _error(c.get(f"{u}/agregar/estimacion", params={"paralelo": "CCC3003-01"}), 409, "sin_fotografia")


# --- Solo lectura ---


def test_ninguna_consulta_nueva_sube_la_version(c, url) -> None:
    v = _ok(c.get(url))["version"]
    for r in (c.get(f"{url}/alumnos-en-comun", params={"paralelo": "CCC3003-01"}),
              c.get(f"{url}/agregar/estimacion", params={"paralelo": "CCC3003-01"}),
              c.post(f"{url}/sugerencias", json=CCC), c.post(f"{url}/simular", json=REPARTE)):
        assert _ok(r)["version"] == v
    assert _ok(c.get(url))["version"] == v


# --- Revisión independiente: toda consulta nueva lee la grilla editada ---


def test_revision_las_consultas_nuevas_leen_la_grilla_editada(c, url) -> None:
    """Tras mover AAA1001-01 de Lu 1-2 a Lu 5-6, las cuatro consultas ven la grilla editada, no la importada."""
    est = c.get(f"{url}/agregar/estimacion", params={"paralelo": "AAA1001-01"})
    ids = [b["bloque"] for b in _ok(est)["bloques"]]
    assert 0 not in ids and 2 in ids
    v = _ok(c.get(url))["version"]
    _ok(c.post(f"{url}/cambios", json={"version": v, "cambio": {"tipo": "mover", **REPARTE}}))
    ids = [b["bloque"] for b in _ok(c.get(f"{url}/agregar/estimacion", params={"paralelo": "AAA1001-01"}))["bloques"]]
    assert 0 in ids and 2 not in ids  # ahora tiene clase en Lu 5-6 y no en Lu 1-2
    e = _ok(c.get(url))
    r = _ok(c.post(f"{url}/sugerencias", json=CCC))
    assert r["alumnosConChoqueAhora"] == e["fotografia"]["resumen"]["alumnosConChoque"] * r["replicas"]
    _error(c.post(f"{url}/simular", json=REPARTE), 422, "sin_clase_en_bloque")  # ya no está en Lu 1-2
    s = _ok(c.post(f"{url}/simular", json={"paralelo": "AAA1001-01", "bloqueDesde": 2, "destino": 0}))
    assert s["antes"] == e["fotografia"]["resumen"] and s["cambianDeParalelo"] == 4
    comunes = _ok(c.get(f"{url}/alumnos-en-comun", params={"paralelo": "AAA1001-01"}))["comunes"]
    assert comunes and comunes != [{"paralelo": "BBB2002-02", "alumnos": 2}, {"paralelo": "CCC3003-01", "alumnos": 1},
                                   {"paralelo": "MAT1000-XX", "alumnos": 1}]  # cambió con el reparto


# --- Sesión 13g: más de una réplica (specs/escenario-ventanas) ---
# Con R = 1 una división de más o de menos no se nota. Con 3 réplicas las cifras en alumnos simulados
# deben ser las de la fotografía tal cual, y las ya divididas, un tercio (algunas no enteras).


@pytest.fixture
def url_r3(c):
    u = crear_b(c)
    assert predecir(c, u, 1, N_SIMULACIONES=3).status_code == 200
    return u


def _foto(tmp_path, url):
    e = Almacen(tmp_path).obtener(url.rsplit("/", 1)[1])
    return e, contexto_vigente(e)


def test_r3_sugerencias_en_alumnos_simulados(c, url_r3, tmp_path) -> None:
    e, ctx = _foto(tmp_path, url_r3)
    bpp = e.catalogo["bloquesPorParalelo"]
    con_choque = sum(1 for ps in ctx["fotografia"] if ps and len(b := [x for p in ps for x in bpp.get(p, [])]) > len(set(b)))
    r = _ok(c.post(f"{url_r3}/sugerencias", json=CCC))
    assert r["replicas"] == 3 and con_choque == 3
    assert r["alumnosConChoqueAhora"] == con_choque  # sin dividir
    assert _ok(c.get(url_r3))["fotografia"]["resumen"]["alumnosConChoque"] == con_choque / 3
    assert [(s["hacia"], s["alumnosConChoqueDespues"]) for s in r["sugerencias"][:2]] == [("Ma 5 - 6", 1), ("Lu 5 - 6", 0)]
    for s in r["sugerencias"]:
        assert s["alumnosConChoqueDespues"] == r["alumnosConChoqueAhora"] + s["deltaAlumnosConChoque"]


def test_r3_en_comun_sin_dividir(c, url_r3, tmp_path) -> None:
    _, ctx = _foto(tmp_path, url_r3)
    r = _ok(c.get(f"{url_r3}/alumnos-en-comun", params={"paralelo": "CCC3003-01"}))
    assert r["replicas"] == 3
    assert r["comunes"] == [{"paralelo": p, "alumnos": sum(1 for ps in ctx["fotografia"] if "CCC3003-01" in ps and p in ps)}
                            for p in ("AAA1001-01", "BBB2002-01", "AAA1001-02")]
    assert [x["alumnos"] for x in r["comunes"]] == [4, 6, 2]


def test_r3_simular_ya_dividido(c, url_r3, tmp_path) -> None:
    _, ctx = _foto(tmp_path, url_r3)
    antes = _ok(c.get(url_r3))
    s = _ok(c.post(f"{url_r3}/simular", json=REPARTE))
    assert s["deltaChoques"] == s["despues"]["choques"] - s["antes"]["choques"] == -1
    v = _ok(c.post(f"{url_r3}/cambios", json={"version": antes["version"], "cambio": {"tipo": "mover", **REPARTE}}))
    assert v["fotografia"]["resumen"] == s["despues"]
    _, despues = _foto(tmp_path, url_r3)
    cambian = sum(1 for a, b in zip(ctx["fotografia"], despues["fotografia"], strict=True) if a != b)
    assert (cambian, s["cambianDeParalelo"]) == (8, 8 / 3)
    assert _ok(c.get(url_r3))["edicion"]["pendientes"][-1]["reubicados"] == cambian  # el Cambio: sin dividir


def test_r3_estimacion_ya_dividida(c, url_r3, tmp_path) -> None:
    _, ctx = _foto(tmp_path, url_r3)
    r = _ok(c.get(f"{url_r3}/agregar/estimacion", params={"paralelo": "CCC3003-01"}))
    assert r["replicas"] == 3
    assert r["bloques"] == [{"bloque": b["bloque"], "alumnos": estimar_agregar(ctx, "CCC3003-01", b["bloque"], 1) / 3}
                            for b in r["bloques"]]
    assert r["bloques"][0] == {"bloque": 0, "alumnos": 2}  # 6 alumnos simulados / 3


# --- Sesión 13g: la estimación lee el paralelo como agregar/simular ---


@pytest.mark.parametrize("escrito", ["CCC3003-1", " CCC3003-01 ", "CCC3003-01"])
def test_estimacion_lee_el_paralelo(c, url, escrito) -> None:
    r = _ok(c.get(f"{url}/agregar/estimacion", params={"paralelo": escrito}))
    assert r == _ok(c.get(f"{url}/agregar/estimacion", params={"paralelo": "CCC3003-01"}))
    assert (r["paralelo"], r["existente"]) == ("CCC3003-01", True) and r["bloques"]


@pytest.mark.parametrize("escrito,mensaje", [("hola", "hola no se puede leer como un paralelo."),
                                              ("", "Falta el paralelo."), ("  ", "Falta el paralelo.")])
def test_estimacion_texto_que_no_es_paralelo(c, url, escrito, mensaje) -> None:
    assert _error(c.get(f"{url}/agregar/estimacion", params={"paralelo": escrito}), 422, "paralelo_invalido") == mensaje


def test_estimacion_paralelo_mal_escrito(c, url_a) -> None:
    """La planilla A tiene FIN100-14 como sigla con guion: FIN100-1401 es un paralelo mal escrito (v09)."""
    m = _error(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "FIN100-1401"}), 422, "paralelo_invalido")
    assert m.startswith("Paralelo mal escrito: ")


def test_estimacion_desconocido_sigue_sin_bloques(c, url) -> None:
    """Un paralelo bien escrito que no está en la grilla no es un error: como un candidato sin horario."""
    r = _ok(c.get(f"{url}/agregar/estimacion", params={"paralelo": "ZZZ9999-1"}))
    assert (r["paralelo"], r["existente"], r["bloques"]) == ("ZZZ9999-01", False, None)
