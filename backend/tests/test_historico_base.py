"""``datos.db``, sus versiones y las rutas de /historico (Sesión BD1, specs/historico-base/SPEC.md)."""

from __future__ import annotations

import hashlib
import sqlite3
import stat
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from apoyo_escenario import alterar, carpeta_bd, cliente, ingresar, predecir
from apoyo_historico import archivado, archivar, crear, objetos, ruta_base, sql, todas_las_celdas
from apoyo_importacion import PLANILLA_A, planilla_minima
from app.carpetas import REPOSITORIO
from app.historico import servicio
from app.historico.base import Base
from app.historico.descripcion import VISTAS
from app.historico.esquema import VERSIONES
from app.main import crear_app


# --- Archivar ---


def test_archivar_y_listar(tmp_path) -> None:
    c = cliente(tmp_path)
    assert c.get("/historico/cargas").json() == {"cargas": []}
    url = crear(c)
    r = archivado(c, url)
    assert (r["carga"], r["periodo"], r["reemplaza"], r["conPrediccion"]) == (1, "2027-1", None, False)
    assert r["filas"]["salas"] == 4 and r["filas"]["clases"] == 16
    assert predecir(c, url, 1).status_code == 200
    assert archivado(c, url, 2)["reemplaza"] == 1
    cargas = c.get("/historico/cargas").json()["cargas"]
    assert [(x["carga"], x["vigente"], x["version"], x["conPrediccion"]) for x in cargas] == [
        (2, True, 2, True), (1, False, 1, False)]
    assert url.endswith(cargas[0]["escenarioId"])
    assert sql(tmp_path, "PRAGMA foreign_key_check") == []


def test_cada_periodo_tiene_su_vigente(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c, planilla_minima())  # sin hoja de asignaturas: vale el periodo que se da
    for periodo in ("2026-2", "2027-1", "2026-2"):
        archivado(c, url, periodo=periodo)
    assert sql(tmp_path, "SELECT periodo, id FROM cargas ORDER BY id") == [("2027-1", 2), ("2026-2", 3)]


def test_archivar_no_cambia_el_escenario_y_en_app_db_solo_anota_quien(tmp_path) -> None:
    """Hasta la Sesión BD6 no tocaba ``app.db``; ahora agrega una fila en ``acciones``, y nada más."""
    c = cliente(tmp_path)
    url = crear(c)
    c.get(url)
    archivo = tmp_path / f"{url.rsplit('/', 1)[1]}.json"

    def app_db() -> dict[str, list]:
        with closing(sqlite3.connect(carpeta_bd(tmp_path) / "app.db")) as con:
            tablas = [t for (t,) in con.execute("SELECT name FROM sqlite_schema WHERE type = 'table'")]
            return {t: con.execute(f"SELECT * FROM {t}").fetchall() for t in tablas if t != "sqlite_sequence"}

    escenario, antes = archivo.read_bytes(), app_db()
    archivado(c, url)
    despues = app_db()
    assert archivo.read_bytes() == escenario
    assert antes.pop("acciones") == [] and len(despues.pop("acciones")) == 1
    assert despues == antes and "cuentas" in antes


def test_un_fallo_a_mitad_no_deja_nada(tmp_path, monkeypatch) -> None:
    c = cliente(tmp_path)
    url = crear(c)
    archivado(c, url)
    antes = {t: sql(tmp_path, f"SELECT * FROM {t}") for t in objetos(tmp_path, "table")}
    completas = servicio.filas_de

    def con_una_mala(e):
        tablas = completas(e)
        tablas["t_clases"][-1]["paralelo"] = "NO-EXISTE"  # ya se escribieron las tablas anteriores
        return tablas

    monkeypatch.setattr(servicio, "filas_de", con_una_mala)
    r = archivar(c, url)
    assert (r.status_code, r.json()["codigo"]) == (500, "historico_ilegible")
    assert {t: sql(tmp_path, f"SELECT * FROM {t}") for t in antes} == antes
    assert c.get(url).json()["version"] == 1
    monkeypatch.undo()
    assert archivado(c, url)["reemplaza"] == 1


@pytest.mark.parametrize("error", [sqlite3.OperationalError, MemoryError])
def test_un_corte_en_cualquier_orden_no_deja_nada(tmp_path, monkeypatch, error) -> None:
    """Falla cada orden SQL de un archivado, una por vez: de la primera al COMMIT."""
    c = cliente(tmp_path)
    url = crear(c)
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

    def solo_datos(ruta, *args, **opciones):
        cortar = {"factory": Cortada} if "datos.db?mode=rw" in str(ruta) else {}
        return conectar(ruta, *args, **opciones, **cortar)

    monkeypatch.setattr(sqlite3, "connect", solo_datos)
    archivado(c, url)
    total, hechas = hechas, 0
    assert total > 100

    def todo():
        return {t: sql(tmp_path, f"SELECT * FROM {t}") for t in objetos(tmp_path, "table")}

    antes = todo()
    for corte in range(1, total + 1):
        hechas = 0
        assert archivar(c, url).status_code == 500, corte
        assert todo() == antes, corte
    corte = 0
    assert archivado(c, url)["reemplaza"] == 2


@pytest.mark.parametrize("periodo", ["2027", "2027-3", "2027-0", "27-1", "2027-1 ", "2027-1\n", "٢٠٢٧-1", ""])
def test_periodo_invalido(tmp_path, periodo) -> None:
    c = cliente(tmp_path)
    r = archivar(c, crear(c), periodo=periodo)
    assert (r.status_code, r.json()["codigo"]) == (422, "periodo_invalido")
    assert not ruta_base(tmp_path).exists()


def test_errores_del_pedido(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c)
    for r, estado, codigo in (
            (archivar(c, url, periodo="2026-2"), 422, "periodo_no_calza"),
            (archivar(c, url, version=9), 409, "version_desactualizada"),
            (archivar(c, "/" + "0" * 32), 404, "escenario_no_encontrado"),
            (c.post("/historico/cargas", json={"periodo": "2027-1"}), 422, "pedido_mal_formado")):
        assert (r.status_code, r.json()["codigo"]) == (estado, codigo)


# --- La huella ---


def test_la_huella_es_el_sha256_del_archivo(tmp_path) -> None:
    c = cliente(tmp_path)
    archivado(c, crear(c))
    assert sql(tmp_path, "SELECT huella_archivo FROM cargas") == [(hashlib.sha256(PLANILLA_A.read_bytes()).hexdigest(),)]


def test_un_escenario_sin_huella_se_archiva_con_null(tmp_path) -> None:
    url = crear(cliente(tmp_path))
    c = alterar(tmp_path, url, lambda d: d["importacion"].pop("huella"))
    archivado(c, url)
    assert sql(tmp_path, "SELECT huella_archivo FROM cargas") == [(None,)]


# --- Quién puede ---


def test_solo_para_administradores(tmp_path) -> None:
    app = crear_app(tmp_path / "e", tmp_path / "bd")
    lector, nadie = ingresar(app, "lector"), TestClient(app, base_url="https://testserver")
    for c, estado in ((lector, 403), (nadie, 401)):
        assert c.get("/historico/cargas").status_code == estado
        assert archivar(c, "/x").status_code == estado
    assert not (tmp_path / "bd" / "datos.db").exists()


def test_sin_carpetas(tmp_path) -> None:
    r = TestClient(crear_app(tmp_path / "e")).get("/historico/cargas")
    assert (r.status_code, r.json()["codigo"]) == (503, "sin_base")
    r = archivar(cliente(None), "/x")
    assert (r.status_code, r.json()["codigo"]) == (503, "sin_carpeta")


@pytest.mark.parametrize("carpeta", [REPOSITORIO, REPOSITORIO / "backend" / "bases"])
def test_no_va_en_el_repositorio(carpeta) -> None:
    with pytest.raises(ValueError, match="BD_RUTA .* dentro del repositorio"):
        Base(carpeta)
    with pytest.raises(ValueError, match="BD_RUTA .* dentro del repositorio"):
        crear_app(None, carpeta)
    assert not (carpeta / "datos.db").exists()


# --- El archivo y sus versiones ---


def test_solo_la_lee_su_usuario(tmp_path) -> None:
    c = cliente(tmp_path)
    archivado(c, crear(c))
    assert stat.S_IMODE(ruta_base(tmp_path).stat().st_mode) == 0o600


@pytest.mark.parametrize("dano", ["mas_nueva", "danada"])
def test_si_no_se_puede_leer_el_resto_funciona(tmp_path, dano) -> None:
    carpeta_bd(tmp_path).mkdir()
    if dano == "danada":
        ruta_base(tmp_path).write_bytes(b"esto no es una base" * 100)
    else:
        with closing(sqlite3.connect(ruta_base(tmp_path))) as con:
            con.execute(f"PRAGMA user_version={len(VERSIONES) + 1}")
    c = cliente(tmp_path)
    url = crear(c)
    assert c.get(url).status_code == 200
    for r in (c.get("/historico/cargas"), archivar(c, url)):
        assert (r.status_code, r.json()["codigo"]) == (500, "historico_ilegible")


def test_una_version_nueva_del_esquema_conserva_lo_archivado(tmp_path) -> None:
    """Como lo hizo la BD2: agrega un elemento a VERSIONES, con su tabla."""
    c = cliente(tmp_path)
    archivado(c, crear(c))
    nueva = (*VERSIONES, "CREATE TABLE t_nueva (carga INTEGER NOT NULL REFERENCES t_cargas (id)) STRICT;")
    with Base(carpeta_bd(tmp_path), nueva).leer() as con:
        assert con.execute("PRAGMA user_version").fetchone()[0] == len(nueva)
        assert con.execute("SELECT COUNT(*) FROM clases").fetchone()[0] == 16
        assert con.execute("SELECT COUNT(*) FROM t_nueva").fetchone()[0] == 0


def test_una_version_que_falla_no_queda_a_medias(tmp_path) -> None:
    with pytest.raises(sqlite3.Error), Base(tmp_path, ("CREATE TABLE a (x); CREATE TABLE a (x);",)).leer():
        pass
    with closing(sqlite3.connect(tmp_path / "datos.db")) as con:
        assert con.execute("PRAGMA user_version").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM sqlite_schema").fetchone()[0] == 0


# --- Qué hay dentro ---


def test_cada_tabla_tiene_su_vista_y_cada_columna_su_descripcion(tmp_path) -> None:
    cliente(tmp_path).get("/historico/cargas")
    vistas = objetos(tmp_path, "view")
    assert len(vistas) == 21 and {f"t_{v}" for v in vistas} == set(objetos(tmp_path, "table"))
    assert set(VISTAS) == set(vistas)
    for vista in vistas:
        columnas = sql(tmp_path, "SELECT name, type FROM pragma_table_info(?)", vista)
        assert [n for n, _ in columnas] == list(VISTAS[vista].columnas), vista
        for nombre, tipo in columnas:
            columna = VISTAS[vista].columnas[nombre]
            assert columna.que_es
            assert (columna.unidad is not None) == (tipo in ("INTEGER", "REAL")), (vista, nombre)
        de_la_tabla = [n for (n,) in sql(tmp_path, "SELECT name FROM pragma_table_info(?)", f"t_{vista}")]
        ocultas = {"vigente"} if vista == "cargas" else set() if vista.startswith("alumno") else {"carga"}
        assert set(de_la_tabla) - {n for n, _ in columnas} == ocultas, vista


def test_no_entran_correos_ni_rut_ni_avisos(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c)
    assert predecir(c, url, 1).status_code == 200
    archivado(c, url, 2)
    celdas = todas_las_celdas(tmp_path)
    assert "ANA PEREZ" in celdas
    todo = "\n".join(celdas)
    assert "@" not in todo and "ejemplo.invalid" not in todo
    assert not celdas & {"X1", "X2", "X3", "X4"}  # los rut inventados de ALUMNOS
    avisos = c.get(url).json()["informe"]["avisos"]
    assert avisos and not [a["codigo"] for a in avisos if a["mensaje"] in todo]
    for texto in ("RESERVADO DECANATO", "CLAVE PROTEGIDA", "ABC12", "FIN100-1401", "ZZZ9999"):
        assert texto not in todo, texto
