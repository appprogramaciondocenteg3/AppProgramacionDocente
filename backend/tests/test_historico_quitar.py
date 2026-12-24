"""Quitar una carga archivada por error (Sesión BD6, specs/escenarios-lista/SPEC.md, sección 4)."""

from __future__ import annotations

import sqlite3

import pytest

from apoyo_escenario import cliente, predecir
from apoyo_historico import archivado, crear, objetos, sql, tablas_de_la_carga
from apoyo_importacion import planilla_minima


def quitar(c, carga: int | str, confirmar: str | None = "true"):
    return c.delete(f"/historico/cargas/{carga}", params={} if confirmar is None else {"confirmar": confirmar})


def filas(carpeta, sin: int = 0) -> dict[str, list[tuple]]:
    """Todas las tablas, sin las filas de la carga ``sin``."""
    return {t: sql(carpeta, f"SELECT * FROM {t} WHERE {'id' if t == 't_cargas' else 'carga'} <> ?", sin)
            for t in tablas_de_la_carga(carpeta)}


def test_quitar_la_vigente_deja_el_periodo_sin_carga(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c, planilla_minima())
    for periodo in ("2026-2", "2027-1", "2027-1"):
        archivado(c, url, periodo=periodo)
    esperadas = filas(tmp_path, sin=3)
    r = quitar(c, 3)
    assert r.status_code == 200 and r.json() == {
        "carga": 3, "periodo": "2027-1", "eraVigente": True, "anterior": 2,
        "escenarioId": url.rsplit("/", 1)[1], "version": 1}
    assert filas(tmp_path) == esperadas
    assert sql(tmp_path, "PRAGMA foreign_key_check") == []
    assert sql(tmp_path, "SELECT periodo, id FROM cargas") == [("2026-2", 1)]
    assert sql(tmp_path, "SELECT DISTINCT periodo FROM salas") == [("2026-2",)]
    assert [(x["carga"], x["vigente"]) for x in c.get("/historico/cargas").json()["cargas"]] == [(2, False), (1, True)]
    assert quitar(c, 1).json()["anterior"] is None
    r = archivado(c, url)  # el número no se vuelve a usar
    assert (r["carga"], r["reemplaza"]) == (4, None)
    assert sql(tmp_path, "SELECT periodo, id FROM cargas") == [("2027-1", 4)]


def test_quitar_una_reemplazada_no_cambia_la_vigente(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c)
    assert predecir(c, url, 1).status_code == 200  # con cifras: también las tablas de la predicción
    archivado(c, url, 2)
    archivado(c, url, 2)
    assert all(sql(tmp_path, f"SELECT COUNT(*) FROM {t}")[0][0] for t in ("t_prediccion_mallas", "t_prediccion_paralelos"))
    esperadas = filas(tmp_path, sin=1)
    r = quitar(c, 1).json()
    assert (r["eraVigente"], r["anterior"]) == (False, None)
    assert filas(tmp_path) == esperadas and sql(tmp_path, "SELECT id FROM cargas") == [(2,)]
    assert sql(tmp_path, "PRAGMA foreign_key_check") == []


def test_errores_del_pedido(tmp_path) -> None:
    c = cliente(tmp_path)
    archivado(c, crear(c))
    antes = filas(tmp_path)
    for confirmar in (None, "false"):
        r = quitar(c, 1, confirmar)
        assert (r.status_code, r.json()["codigo"]) == (422, "falta_confirmar")
        assert "no se puede deshacer" in r.json()["mensaje"]
    assert (quitar(c, 2).status_code, quitar(c, 2).json()["codigo"]) == (404, "carga_no_encontrada")
    for mala in (0, -1, "x", 10**30):
        assert (quitar(c, mala).status_code, quitar(c, mala).json()["codigo"]) == (422, "pedido_mal_formado")
    assert filas(tmp_path) == antes


@pytest.mark.parametrize("error", [sqlite3.OperationalError, MemoryError])
def test_un_corte_en_cualquier_orden_no_deja_nada(tmp_path, monkeypatch, error) -> None:
    """Falla cada orden SQL de quitar, una por vez: de la primera al COMMIT."""
    c = cliente(tmp_path)
    url = crear(c)
    for _ in range(3):
        archivado(c, url)
    hechas, corte = 0, 0

    class Cortada(sqlite3.Connection):
        def execute(self, *args):
            nonlocal hechas
            hechas += 1
            if hechas == corte:
                raise error("puesto por la prueba")
            return super().execute(*args)

    conectar = sqlite3.connect
    monkeypatch.setattr(sqlite3, "connect", lambda ruta, *a, **o: conectar(
        ruta, *a, **o, **({"factory": Cortada} if "datos.db?mode=rw" in str(ruta) else {})))
    assert quitar(c, 3).status_code == 200
    total = hechas
    assert total > len(objetos(tmp_path, "table"))
    antes, anotadas = filas(tmp_path), len(c.get("/acciones").json()["acciones"])
    for corte in range(1, total + 1):
        hechas = 0
        assert quitar(c, 2).status_code == 500, corte
        assert filas(tmp_path) == antes, corte
    corte = 0
    assert len(c.get("/acciones").json()["acciones"]) == anotadas
    assert quitar(c, 2).status_code == 200
