"""Las consultas de Ignacio sobre los alumnos (specs/alumnos-periodo/SPEC.md, sección 5), leídas del SPEC y corridas
en la consola. Lo esperado está calculado a mano desde ``apoyo_alumnos.PERIODO_1`` y ``PERIODO_2``."""

from __future__ import annotations

import pytest

from apoyo_alumnos import PERIODO_1, PERIODO_2, alumno, archivo, cargado, rut
from apoyo_escenario import cliente, predecir
from apoyo_historico import archivado, consulta, crear, sql
from apoyo_importacion import RAIZ

SPEC = RAIZ / "specs" / "alumnos-periodo" / "SPEC.md"


@pytest.fixture
def c(tmp_path):
    c = cliente(tmp_path)
    cargado(c, archivo(*PERIODO_1), "2026-2")
    cargado(c, archivo(*PERIODO_2), "2027-1")
    return c


def correr(c, numero: str) -> list[list]:
    r = c.post("/historico/consola", json={"sql": consulta(numero, SPEC)})
    assert r.status_code == 200, r.text
    return r.json()["filas"]


def n(quien: int) -> str:
    return rut(quien, "normal")


def test_1_quien_repite(c) -> None:
    """El mismo RUT escrito de dos formas es un solo alumno; quien no tiene RUT no se cruza con nadie."""
    assert correr(c, "1") == [["2027-1", n(1), "ICI", "AAA1001", 2]]
    cargado(c, archivo(alumno(1, "AAA1001-1, AAA1001-2")), "2027-2")
    assert correr(c, "1")[1:] == [["2027-2", n(1), "ICI", "AAA1001", 3]]


def test_2_quien_desaparecio_sin_egresar(c) -> None:
    esperado = [["2026-2", "2027-1", n(3), "ICI", 2024, 1, 0], ["2026-2", "2027-1", n(4), "ICI", 2024, 0, 2]]
    assert correr(c, "2") == esperado


def test_3_reales_contra_la_prediccion(tmp_path, c) -> None:
    assert correr(c, "3a")[:4] == [["2026-2", "AAA1001", 4, None, None], ["2026-2", "BBB2002", 1, None, None],
                                   ["2026-2", "CCC3003", 1, None, None], ["2026-2", "OII4001", 1, None, None]]
    assert [f[1:4] for f in correr(c, "3b") if f[0] == "2026-2"] == [
        ["AAA1001-01", 3, None], ["AAA1001-02", 2, None], ["BBB2002-01", 1, None], ["CCC3003-01", 1, None], ["OII4001-01", 1, None]]
    url = crear(c)
    assert predecir(c, url, 1, N_SIMULACIONES=4).status_code == 200
    archivado(c, url, 2)
    predichas = dict(sql(tmp_path, "SELECT asignatura, sin_homologar + homologando FROM prediccion_asignaturas"))
    por_paralelo = dict(sql(tmp_path, "SELECT paralelo, alumnos FROM prediccion_paralelos"))
    asignaturas = {f[1]: f[2:] for f in correr(c, "3a") if f[0] == "2027-1"}
    assert asignaturas.pop("IER010") == [1, None, None]
    reales = {"AAA1001": 2, "BBB2002": 1}
    assert asignaturas == {a: [reales.get(a, 0), k, reales.get(a, 0) - k] for a, k in predichas.items()}
    assert any(k and a not in reales for a, k in predichas.items())  # se predijo y nadie la cursó: es la mayor diferencia
    paralelos = {f[1]: f[2:] for f in correr(c, "3b") if f[0] == "2027-1"}
    assert paralelos.pop("IER010-100") == [1, None, None]  # está en el horario, pero no se predijo: no es 0
    reales = {"AAA1001-01": 2, "BBB2002-01": 1}
    assert paralelos == {p: [reales.get(p, 0), k, reales.get(p, 0) - k] for p, k in por_paralelo.items()}
    assert any(k and p not in reales for p, k in por_paralelo.items())


def test_4_por_egresar(c) -> None:
    assert correr(c, "4") == [["2026-2", n(2), "ICI", 2024, "CCC3003", 1], ["2027-1", n(5), "ICI", 2025, "AAA1001", 0]]


def test_5_los_mejores(c) -> None:
    assert correr(c, "5") == [
        ["2026-2", "ICI", 2024, n(2), 6.1, 1], ["2026-2", "ICI", 2024, n(4), 6.1, 1], ["2026-2", "ICI", 2024, n(1), 5, 3],
        ["2026-2", "ICI", 2024, n(3), 4.2, 4], ["2026-2", "INF", 2024, None, 7, 1],
        ["2027-1", "ICI", 2024, n(1), 5.1, 1], ["2027-1", "ICI", 2025, n(5), 6, 1], ["2027-1", "ICI", 2025, n(6), 5.9, 2]]
