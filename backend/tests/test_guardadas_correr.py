"""Correr una consulta guardada, y qué queda escrito (Sesión BD4, specs/consultas-guardadas/SPEC.md)."""

from __future__ import annotations

import sqlite3
import threading
from contextlib import closing

import pytest

from apoyo_alumnos import PERIODO_1, PERIODO_2, archivo, cargado, rut
from apoyo_escenario import CLAVE, carpeta_bd, ingresar
from apoyo_guardadas import BASE, SQL, acciones, borrar, cambiar, correr, dar, en_app_db, error, guardar, m  # noqa: F401 — ``m`` es la fixture
from apoyo_historico import consulta, ruta_base
from apoyo_importacion import RAIZ
from app.cuentas import base as base_cuentas
from app.cuentas.servicio import Cuentas
from app.historico import consola
from app.main import crear_app

SPEC_ALUMNOS = RAIZ / "specs" / "alumnos-periodo" / "SPEC.md"


# --- Correr ---


def test_las_primeras_consultas(m) -> None:
    """Las seis de specs/alumnos-periodo, guardadas, dan lo mismo que en la consola."""
    cargado(m.ana, archivo(*PERIODO_1), "2026-2")
    cargado(m.ana, archivo(*PERIODO_2), "2027-1")
    for numero in ("1", "2", "3a", "3b", "4", "5"):
        orden = consulta(numero, SPEC_ALUMNOS)
        g = guardar(m.ana, f"Consulta {numero}", orden)
        r = correr(m.ana, g)
        assert r.status_code == 200 and r.json()["filas"], numero
        assert r.json() == {**m.ana.post("/historico/consola", json={"sql": orden}).json(), "version": 1}


@pytest.mark.parametrize("orden", [
    "DELETE FROM t_alumnos", "SELECT * FROM sqlite_master", "SELECT 1; SELECT 2", "no es sql", "-- nada",
    "SELECT * FROM guardadas", "SELECT * FROM cuentas", "ATTACH '{app_db}' AS x", "ATTACH 'file:{app_db}?mode=ro' AS x",
])
def test_pasa_por_la_misma_consola_y_no_ve_app_db(m, orden) -> None:
    app_db = carpeta_bd(m.carpeta) / "app.db"
    assert app_db.exists()
    orden = orden.format(app_db=app_db)
    r, directa = correr(m.ana, guardar(m.ana, sql=orden)), m.ana.post("/historico/consola", json={"sql": orden})
    assert r.status_code == directa.status_code == 422 and r.json() == directa.json()


def test_los_mismos_limites_y_los_mismos_turnos(m, monkeypatch) -> None:
    sin_fin = "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) SELECT {} FROM r"
    muchas = correr(m.ana, guardar(m.ana, sql=sin_fin.format("n"))).json()
    assert len(muchas["filas"]) == consola.FILAS and muchas["hayMas"] is True
    monkeypatch.setattr(consola, "SEGUNDOS", 1.5)
    larga, corta = guardar(m.ana, sql=sin_fin.format("count(*)")), guardar(m.ana, sql="SELECT 1")
    corriendo, codigos = threading.Semaphore(0), []

    class Avisa(consola._Vigilante):
        def __init__(self) -> None:
            super().__init__()
            corriendo.release()

    monkeypatch.setattr(consola, "_Vigilante", Avisa)
    hilos = [threading.Thread(target=lambda: codigos.append(correr(m.ana, larga).json()["codigo"]))
             for _ in range(consola.A_LA_VEZ)]
    for h in hilos:
        h.start()
    for _ in hilos:
        assert corriendo.acquire(timeout=5)
    error(m.ana.post("/historico/consola", json={"sql": "SELECT 1"}), 409, "consola_ocupada")
    error(correr(m.ana, corta), 409, "consola_ocupada")
    for h in hilos:
        h.join()
    assert codigos == ["tiempo_agotado"] * consola.A_LA_VEZ and correr(m.ana, corta).json()["filas"] == [[1]]


# --- Qué queda escrito ---


def test_un_rut_no_se_guarda(m, caplog) -> None:
    g = guardar(m.ana)
    secreto = rut(1)
    for forma in ("puntos", "normal", "suelto"):
        valor = rut(1, forma)
        for que in ({"nombre": f"El {valor}"}, {"sql": f"SELECT * FROM alumnos WHERE rut = '{valor}'"}):
            for r in (m.ana.post(BASE, json={"nombre": "n", "sql": SQL, **que}), cambiar(m.ana, g, **que)):
                error(r, 422, "guardada_con_rut")
                assert valor not in r.text
    assert en_app_db(m, "SELECT nombre, sql, version FROM guardadas") == [("Por periodo", SQL, 1)]
    archivos = b"".join(a.read_bytes() for a in carpeta_bd(m.carpeta).glob("app.db*"))
    assert secreto.encode() not in archivos and secreto not in caplog.text


def test_solo_va_en_app_db_y_sin_registro(m, caplog) -> None:
    caplog.set_level("DEBUG")
    cargado(m.ana, archivo(*PERIODO_1), "2026-2")  # para que exista datos.db
    g = guardar(m.ana, "nombre-secreto", "SELECT 'texto-secreto', * FROM no_existe")
    correr(m.ana, g)
    dar(m, g, "eva")
    borrar(m.eva, g)
    assert en_app_db(m, "SELECT count(*) FROM guardadas") == [(1,)]
    datos = b"".join(a.read_bytes() for a in ruta_base(m.carpeta).parent.glob("datos.db*"))
    assert datos and b"-secreto" not in datos
    assert "-secreto" not in caplog.text and "-secreto" not in m.otro.get("/acciones").text


def test_app_db_pasa_de_la_version_3_a_la_4(tmp_path, monkeypatch) -> None:
    bd = carpeta_bd(tmp_path)
    with monkeypatch.context() as mp:
        mp.setattr(base_cuentas, "_VERSIONES", base_cuentas._VERSIONES[:3])
        Cuentas(bd).crear("ana@ejemplo.invalid", "administrador", CLAVE, debe_cambiar=False)
        with closing(sqlite3.connect(bd / "app.db")) as con, con:
            con.execute("INSERT INTO acciones (fecha, cuenta, accion, periodo) VALUES ('2026-12-24', 1, 'archivar', '2027-1')")
            assert con.execute("PRAGMA user_version").fetchone() == (3,)
    ana = ingresar(crear_app(tmp_path, bd), "administrador", "ana@ejemplo.invalid")
    assert guardar(ana)["id"] == 1
    assert ana.get("/acciones").json()["acciones"] == [
        {"fecha": "2026-12-24", "persona": "ana@ejemplo.invalid", "accion": "archivar", "escenarioId": None, "version": None,
         "carga": None, "periodo": "2027-1", "guardadaId": None, "paraPersona": None}]
    with closing(sqlite3.connect(bd / "app.db")) as con:
        assert con.execute("PRAGMA user_version").fetchone() == (4,)
        assert con.execute("PRAGMA foreign_key_check").fetchall() == []
    with monkeypatch.context() as mp, pytest.raises(ValueError, match="más nueva"):  # el código anterior no arranca
        mp.setattr(base_cuentas, "_VERSIONES", base_cuentas._VERSIONES[:3])
        Cuentas(bd)
