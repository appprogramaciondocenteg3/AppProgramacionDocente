"""Sesión RC2 (specs/movimientos-confirmados): ``/sugerencias`` y ``/simular`` con las reglas confirmadas."""

from __future__ import annotations

import pytest

from apoyo_escenario import cliente, crear_b, importar, leer_b, planilla_b, predecir

CCC = {"paralelo": "CCC3003-01", "bloqueDesde": 1}
LAB = {"paralelo": "DDD4004-01", "bloqueDesde": 16, "destino": 20}
PROTEGIDA = "Ju 7 - 8 es clave protegida de la Escuela"
CIFRAS = ("alumnosConChoque", "choques", "ventanasPorAlumno", "desbalance")
CAMPOS_13B2 = {"escenarioId", "version", "forma", "antes", "despues", "delta", "deltaVentanas", "deltaDesbalance",
               "reubicados", "salaDestino", "segundos"}


@pytest.fixture
def c(tmp_path):
    return cliente(tmp_path)


@pytest.fixture
def url(c):
    u = crear_b(c)
    assert predecir(c, u, 1).status_code == 200
    return u


def _con_laboratorio(c, **celdas) -> str:
    """DDD4004-1 como laboratorio en S2 y S3 de Mi 5-6; ``celdas``: {"f25_c13": valor}."""
    h = leer_b("horario.json")
    h[18][9] = "LABORATORIO"
    h[18][13:18] = ["DDD4004-1", "LABORATORIO", "BETO", "S3", 20]
    for k, v in celdas.items():
        f, col = k[1:].split("_c")
        h[int(f)][int(col)] = v
    u = "/escenarios/" + importar(c, planilla_b(HorariosYSalas=h)).json()["escenarioId"]
    assert predecir(c, u, 1).status_code == 200
    return u


def _ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def test_sugerencias_con_los_bloqueados_al_final(c, url) -> None:
    s = _ok(c.post(f"{url}/sugerencias", json={**CCC, "reubicar": False}))["sugerencias"]
    assert len(s) == 33 and [x["idHasta"] for x in s if x["bloqueado"]] == [s[-1]["idHasta"]] == [24]
    assert s[-1]["motivo"] == PROTEGIDA and s[-1]["conflictosDetallados"][-1]["tipo"] == "duro"
    dos = _ok(c.post(f"{url}/sugerencias", json={"paralelo": "AAA1001-01", "bloqueDesde": 0, "reubicar": False}))
    assert [(x["idHasta"], x["motivo"]) for x in dos["sugerencias"] if x["bloqueado"]] == \
        [(x["idHasta"], x["motivo"]) for x in dos["sugerencias"][-2:]] == \
        [(24, PROTEGIDA), (16, "ANA ya hace clases ahí (DDD4004-01)")]


@pytest.mark.parametrize("forma", ["repartir", "afectados"])
def test_simular_un_destino_bloqueado(c, url, forma) -> None:
    """Se permite y lo dice: sirve para decidir la excepción. No guarda nada."""
    r = _ok(c.post(f"{url}/simular", json={**CCC, "destino": 24, "forma": forma, "reubicar": False}))
    assert (r["bloqueado"], r["motivo"], r["delta"]) == (True, PROTEGIDA, -1)
    if forma == "afectados":
        assert r["despues"]["ventanasPorAlumno"] == 4 / 9
    assert _ok(c.get(url))["version"] == r["version"] == 2
    ocupado = _ok(c.post(f"{url}/simular", json={"paralelo": "AAA1001-01", "bloqueDesde": 0, "destino": 16,
                                                 "forma": forma}))
    assert (ocupado["bloqueado"], ocupado["motivo"]) == (True, "ANA ya hace clases ahí (DDD4004-01)")


def test_simular_conserva_los_campos_anteriores(c, url) -> None:
    r = _ok(c.post(f"{url}/simular", json={**CCC, "destino": 14, "salaDestino": 14}))
    nuevos_13e2 = {"deltaChoques", "cambianDeParalelo"}  # Sesión 13e2: solo se agregan
    assert set(r) == CAMPOS_13B2 | {"bloqueado", "motivo", "salasDestino"} | nuevos_13e2
    assert (r["bloqueado"], r["motivo"], r["salasDestino"]) == (False, None, [{"columna": 13, "salaDestino": 14}])


def test_laboratorio_en_dos_salas_igual_en_las_dos_formas(c) -> None:
    u = _con_laboratorio(c)
    r = {f: _ok(c.post(f"{u}/simular", json={**LAB, "forma": f})) for f in ("repartir", "afectados")}
    for x in r.values():
        # V-23 (Sesión 13g): el choque ya no suma 7 ventanas; en el modo antiguo eran 16 / 9.
        assert tuple(x["despues"][k] for k in CIFRAS) == (1, 1, 9 / 9, 0.5)
        assert x["salasDestino"] == [{"columna": 8, "salaDestino": 14}, {"columna": 13, "salaDestino": 9}]
        assert x["salaDestino"] == 14
    otra = _ok(c.post(f"{u}/simular", json={**LAB, "columna": 13, "salaDestino": 4}))
    assert otra["salasDestino"] == [{"columna": 13, "salaDestino": 4}, {"columna": 8, "salaDestino": 9}]
    assert otra["despues"] == r["repartir"]["despues"]


@pytest.mark.parametrize("forma", ["repartir", "afectados"])
def test_laboratorio_sin_sala_para_las_dos(c, forma) -> None:
    u = _con_laboratorio(c, f25_c13="RESERVADO")
    r = c.post(f"{u}/simular", json={**LAB, "destino": 23, "forma": forma})
    assert (r.status_code, r.json()["codigo"]) == (422, "sin_sala_libre")
    assert r.json()["mensaje"] == "No hay salas libres en Ju 5 - 6 para las 2 salas de DDD4004-01."
