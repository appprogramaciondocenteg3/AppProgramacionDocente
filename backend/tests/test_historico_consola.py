"""La consola SQL y el esquema del histórico (Sesión BD3, specs/historico-consola/SPEC.md)."""

from __future__ import annotations

import logging
import sqlite3
import threading
import time
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from apoyo_escenario import carpeta_bd, cliente, ingresar, predecir
from apoyo_historico import archivado, consulta, crear, objetos, ruta_base, sql
from app.historico import consola
from app.main import crear_app

SIN_FIN = "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) SELECT count(*) FROM r"


def hasta(n: int) -> str:
    return f"WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r LIMIT {n}) SELECT n FROM r"


@pytest.fixture
def historico(tmp_path):
    """``importacion-a`` con predicción, archivada dos veces en 2027-1."""
    c = cliente(tmp_path)
    url = crear(c)
    assert predecir(c, url, 1, N_SIMULACIONES=4).status_code == 200
    archivado(c, url, 2)
    archivado(c, url, 2)
    return tmp_path, c


def pedir(c: TestClient, orden: str):
    return c.post("/historico/consola", json={"sql": orden})


def filas(c: TestClient, orden: str) -> list:
    r = pedir(c, orden)
    assert r.status_code == 200, r.text
    return r.json()["filas"]


def rechazo(c: TestClient, orden: str) -> tuple[int, str]:
    r = pedir(c, orden)
    return r.status_code, r.json()["codigo"]


NO_PERMITIDO = (422, "sql_no_permitido")


# --- Lo que se puede ---


def test_una_consulta(historico) -> None:
    _, c = historico
    r = pedir(c, "SELECT periodo, bloque, bloque FROM Bloques WHERE bloque < 2 ORDER BY bloque;  -- fin")
    assert r.json() == {"columnas": ["periodo", "bloque", "bloque"],
                        "filas": [["2027-1", 0, 0], ["2027-1", 1, 1]], "hayMas": False}
    assert pedir(c, "SELECT sala FROM (SELECT nombre AS sala FROM salas WHERE columna = 0)").json() == {
        "columnas": ["sala"], "filas": [], "hayMas": False}


@pytest.mark.parametrize("numero", ["3a", "3b", "4", "5a", "5b", "5c"])
def test_las_consultas_de_ignacio(historico, numero) -> None:
    carpeta, c = historico
    esperadas = [list(f) for f in sql(carpeta, consulta(numero))]
    assert esperadas and filas(c, consulta(numero)) == esperadas


def test_un_cte_con_el_nombre_de_una_vista(historico) -> None:
    """La suplanta, y no muestra nada que no se pueda leer ya: la seguridad es lo que hay en la base (A19)."""
    _, c = historico
    assert filas(c, "WITH clases AS (SELECT 'otra' AS paralelo) SELECT paralelo FROM clases") == [["otra"]]
    assert filas(c, "WITH clases AS (SELECT * FROM t_clases) SELECT count(*) FROM clases") == [[32]]
    assert rechazo(c, "WITH clases AS (SELECT * FROM sqlite_master) SELECT * FROM clases") == NO_PERMITIDO


def test_count(historico) -> None:
    _, c = historico
    assert filas(c, 'WITH "a""b" AS (SELECT 1 UNION SELECT 2) SELECT count(*) FROM "a""b"') == [[2]]
    assert filas(c, "SELECT COUNT(*) FROM clases") == [[16]]
    assert filas(c, "SELECT count(*) FROM t_clases") == [[32]]  # las dos cargas
    assert rechazo(c, "SELECT count(*) FROM sqlite_sequence") == NO_PERMITIDO  # no existe en una base vacía
    # De un CTE: llega al autorizador con el nombre del CTE y sin columna.
    assert filas(c, "WITH z AS (SELECT * FROM clases) SELECT count(*), (SELECT 'x' FROM z LIMIT 1) FROM z") == [[16, "x"]]


def test_la_base_nace_con_la_primera_consulta(tmp_path) -> None:
    c = cliente(tmp_path)
    assert not ruta_base(tmp_path).exists()
    assert filas(c, "SELECT * FROM clases") == []


def test_todas_las_funciones_de_la_lista_existen_o_son_de_otra_version() -> None:
    """Un nombre mal escrito en la lista sería una función negada sin que nadie lo note."""
    con = sqlite3.connect(":memory:")
    existen = {n for (n,) in con.execute("SELECT DISTINCT name FROM pragma_function_list")}
    segun_la_version = {"median", "percentile", "percentile_cont", "percentile_disc", "string_agg", "concat",
                        "concat_ws", "if", "iif", "timediff", "unixepoch", "format", "ceil", "ceiling", "floor", "trunc",
                        "mod", "sqrt", "pow", "power", "exp", "ln", "log", "log10", "log2"}
    assert consola.FUNCIONES - existen <= segun_la_version


# --- Lo que no ---


@pytest.mark.parametrize("orden", [
    "SELECT * FROM sqlite_master", "SELECT count(*) FROM sqlite_schema", "SELECT * FROM sqlite_temp_schema",
    "SELECT * FROM sqlite_sequence", "SELECT * FROM pragma_table_info('t_clases')", "SELECT * FROM pragma_database_list",
    "SELECT * FROM json_each('[1]')", "SELECT count(*) FROM json_each('[1]')", "SELECT 1 FROM JSON_TREE('[1]')",
    "SELECT count(*) FROM pragma_table_info('t_clases')", "SELECT 1 FROM dbstat", "SELECT zeroblob(500000000)", "SELECT randomblob(9)", "SELECT load_extension('x')",
    "SELECT sqlite_version()", "PRAGMA query_only = 0", "PRAGMA table_info(t_clases)", "PRAGMA journal_mode = DELETE",
    "CREATE TEMP TABLE x (y)", "CREATE TEMP VIEW x AS SELECT 1", "CREATE TABLE x (y)",
    "CREATE VIRTUAL TABLE temp.x USING fts5(y)", "INSERT INTO t_mallas VALUES (1, 'X', 'X')",
    "UPDATE t_cargas SET vigente = 0", "DELETE FROM t_clases RETURNING *", "DROP VIEW clases", "BEGIN", "SAVEPOINT x",
    "VACUUM", "VACUUM INTO '/tmp/no-debe-existir.db'", "REINDEX", "ANALYZE", "DETACH main", "EXPLAIN DELETE FROM t_clases",
])
def test_solo_lee(historico, orden) -> None:
    carpeta, c = historico
    archivos = [ruta_base(carpeta), carpeta_bd(carpeta) / "app.db"]
    antes = [a.read_bytes() for a in archivos]
    assert rechazo(c, orden) == NO_PERMITIDO
    assert [a.read_bytes() for a in archivos] == antes


def test_no_ve_app_db(historico) -> None:
    carpeta, c = historico
    app_db = carpeta_bd(carpeta) / "app.db"
    assert app_db.exists()
    for orden in (f"ATTACH '{app_db}' AS x", f"ATTACH 'file:{app_db}?mode=ro' AS x", "ATTACH ':memory:' AS x",
                  "SELECT * FROM cuentas", "SELECT * FROM app.cuentas"):
        assert rechazo(c, orden) in (NO_PERMITIDO, (422, "sql_invalido")), orden


def test_attach_no_pasa_aunque_el_autorizador_lo_deje(historico, monkeypatch) -> None:
    carpeta, c = historico
    monkeypatch.setattr(consola, "ACCIONES", consola.ACCIONES | {sqlite3.SQLITE_ATTACH})
    r = pedir(c, f"ATTACH '{carpeta_bd(carpeta) / 'app.db'}' AS x")
    assert r.status_code == 422 and "too many attached" in r.json()["mensaje"]


def test_el_archivo_se_abre_en_solo_lectura(historico, monkeypatch) -> None:
    _, c = historico
    monkeypatch.setattr(consola, "ACCIONES", consola.ACCIONES | {sqlite3.SQLITE_DELETE})
    assert rechazo(c, "DELETE FROM t_clase_profesores") == (500, "historico_ilegible")
    assert filas(c, "SELECT count(*) > 0 FROM clase_profesores") == [[1]]


@pytest.mark.parametrize(("orden", "codigo", "trae"), [
    ("", "sql_vacio", "Escribe"), ("  -- nada", "sql_vacio", "Escribe"),
    ("SELEC 1", "sql_invalido", "SELEC"), ("SELECT rut FROM clases", "sql_invalido", "no such column: rut"),
    ("SELECT 1; SELECT 2", "sql_invalido", "una sola"), ("SELECT ?", "sql_invalido", "parámetros"),
    ("SELECT :a", "sql_invalido", "parámetros"), ("SELECT '\0'", "sql_invalido", "nulo"),
    ("SELECT abs(-9223372036854775807 - 1)", "sql_invalido", "overflow"),
    ("SELECT " + "1," * 100 + "1", "sql_invalido", "too many columns"),
    ("SELECT 1 --" + "x" * consola.LARGO_SQL, "sql_demasiado_largo", "20000"),
    ("SELECT 'a' LIKE '" + "%" * 1001 + "'", "sql_invalido", "too complex"),
    ("DROP TABLE t_clases", "sql_no_permitido", "SELECT"), ("SELECT hex(zeroblob(1))", "sql_no_permitido", "«zeroblob»"),
    ("SELECT * FROM sqlite_master", "sql_no_permitido", "«sqlite_master»"),
])
def test_dice_que_esta_mal(historico, orden, codigo, trae) -> None:
    _, c = historico
    r = pedir(c, orden)
    assert (r.status_code, r.json()["codigo"]) == (422, codigo), r.text
    assert trae in r.json()["mensaje"]


@pytest.mark.parametrize("cuerpo", ["{}", '{"sql": 1}', '{"sql": "SELECT 1", "x": 1}'])
def test_pedido_mal_formado(tmp_path, cuerpo) -> None:
    r = cliente(tmp_path).post("/historico/consola", content=cuerpo, headers={"content-type": "application/json"})
    assert (r.status_code, r.json()["codigo"]) == (422, "pedido_mal_formado")


def test_medio_caracter_de_utf16(tmp_path) -> None:
    r = cliente(tmp_path).post("/historico/consola", content='{"sql": "SELECT \'\\ud800\'"}',
                               headers={"content-type": "application/json"})
    assert (r.status_code, r.json()["codigo"]) == (422, "sql_invalido")


# --- Los topes ---


@pytest.mark.parametrize("orden", [
    SIN_FIN,
    SIN_FIN.replace("count(*)", "n"),  # entrega filas sin parar: la corta el tiempo si no la cortan las filas
    "SELECT count(*) FROM bloques a, bloques b, bloques c, bloques d, bloques e, bloques f, bloques g",
])
def test_tope_de_tiempo(historico, monkeypatch, orden) -> None:
    _, c = historico
    monkeypatch.setattr(consola, "SEGUNDOS", 0.3)
    monkeypatch.setattr(consola, "FILAS", 10**9)
    monkeypatch.setattr(consola, "TOTAL", 10**12)
    inicio = time.monotonic()
    assert rechazo(c, orden) == (422, "tiempo_agotado")
    assert time.monotonic() - inicio < 3


def test_el_tiempo_corre_tambien_al_preparar(historico, monkeypatch) -> None:
    _, c = historico
    monkeypatch.setattr(consola, "SEGUNDOS", -1)
    assert rechazo(c, "SELECT 1") == (422, "tiempo_agotado")


def test_tope_de_filas(historico) -> None:
    _, c = historico
    for pedidas, entregadas, hay_mas in ((5000, 5000, False), (5001, 5000, True), (10**9, 5000, True)):
        r = pedir(c, hasta(pedidas)).json()
        assert (len(r["filas"]), r["filas"][-1], r["hayMas"]) == (entregadas, [entregadas], hay_mas)


def test_tope_del_total(historico, monkeypatch) -> None:
    _, c = historico
    r = pedir(c, hasta(5000).replace("SELECT n FROM", "SELECT printf('%.*c', 99000, 'a') FROM"))
    assert r.json()["hayMas"] and len(r.json()["filas"]) == consola.TOTAL // 99000
    assert len(r.content) < consola.TOTAL * 1.1
    # Se cuenta lo que se envía: un carácter de control ocupa 6 bytes en JSON, y un número largo, más de 8.
    for celda in ("replace(printf('%.*c', 990, 'a'), 'a', char(1))", ",".join(["1.0 / (n + 2)"] * 100)):
        r = pedir(c, hasta(5000).replace("SELECT n FROM", f"SELECT {celda} FROM"))
        assert r.json()["hayMas"] and len(r.content) < consola.TOTAL * 1.1
    monkeypatch.setattr(consola, "TOTAL", 10)
    assert rechazo(c, "SELECT 'mas de diez letras'") == (422, "resultado_demasiado_grande")


def test_tope_de_cada_celda(historico, monkeypatch) -> None:
    _, c = historico
    # SQLite 3.45 entregaba estos como NULL, y con el nombre de la sala perdido, sin decir nada.
    for orden in ("printf('%.*c', 500000000, 'a')", "format('%.*c', 100001, 'a')", "nombre || printf('%.*c', 100001, 'a')",
                  "printf('%s%s', printf('%.*c', 60000, 'a'), printf('%.*c', 60000, 'a'))"):
        assert rechazo(c, f"SELECT {orden} FROM salas") == (422, "resultado_demasiado_grande"), orden
    assert filas(c, "SELECT length(printf('%.*c', 99000, 'a')), printf(NULL), printf('%.1f', 2.25)") == [[99000, None, "2.3"]]
    monkeypatch.setattr(consola, "FUNCIONES", consola.FUNCIONES | {"zeroblob"})
    assert rechazo(c, "SELECT zeroblob(500000000)") == (422, "resultado_demasiado_grande")
    assert filas(c, "SELECT length(zeroblob(1000))") == [[1000]]


@pytest.mark.parametrize("fila", [
    "+".join(["(a GLOB p)"] * 80) + " FROM (SELECT x.a, y.p FROM x, y LIMIT 1)",
    ", ".join(["length(replace(a, b, ''))"] * 90) + " FROM (SELECT x.a, y.b FROM x, y LIMIT 1)",
])
def test_una_fila_no_pasa_del_tiempo(historico, monkeypatch, fila) -> None:
    """SQLite solo mira el reloj en los saltos del programa, y en una fila no hay: así pasaba de 100 segundos."""
    _, c = historico
    monkeypatch.setattr(consola, "SEGUNDOS", 0.3)
    textos = ("WITH x AS MATERIALIZED (SELECT printf('%.*c', 99000, 'a') a), y AS MATERIALIZED (SELECT "
              "printf('%.*c', 49000, 'a') || 'b' b, '*' || replace(printf('%.*c', 330, 'x'), 'x', '[a]') || 'b' p) ")
    inicio = time.monotonic()
    assert rechazo(c, f"{textos} SELECT {fila}") == (422, "tiempo_agotado")
    assert time.monotonic() - inicio < 3


def test_cada_barrera_del_tiempo_por_separado() -> None:
    """Se tapan entre ellas: quitar una no se nota desde la ruta."""
    vigilante = consola._Vigilante()
    leer = sqlite3.SQLITE_READ, "clases", "bloque", "main", None
    assert vigilante.autorizar(*leer) == sqlite3.SQLITE_OK
    vigilante.vencio = True
    assert vigilante.autorizar(*leer) == sqlite3.SQLITE_DENY
    with pytest.raises(sqlite3.OperationalError):
        consola._leer(iter([(1,)]), vigilante)


def test_instr_no_se_demora_y_mira_el_reloj(historico) -> None:
    """La de SQLite tarda unos 60 ms en cada una de estas: 200 en una fila eran 12 segundos."""
    _, c = historico
    textos = ("WITH x AS MATERIALIZED (SELECT printf('%.*c', 99000, 'a') a), "
              "y AS MATERIALIZED (SELECT printf('%.*c', 49000, 'a') || 'b' b) ")
    inicio = time.monotonic()
    assert filas(c, textos + "SELECT " + "+".join(["instr(a, b)"] * 200) + " FROM x, y") == [[0]]
    assert time.monotonic() - inicio < 3
    vigilante = consola._Vigilante()
    with closing(sqlite3.connect(":memory:")) as con, closing(sqlite3.connect(":memory:")) as aparte:
        consola._asegurar(con, vigilante, aparte)
        con.set_authorizer(None)
        con.set_progress_handler(None, 0)
        assert con.execute("SELECT instr('ab', 'b')").fetchone() == (2,)
        vigilante.vencio = True
        with pytest.raises(sqlite3.OperationalError):
            con.execute("SELECT instr('ab', 'b')").fetchone()


def test_las_funciones_propias_dan_lo_mismo_que_las_de_sqlite() -> None:
    valores = [None, 0, -1, 2**60, 1.0, -0.0, 1.5, 1 / 3, 1e-5, 0.0001, 1e15, 2.5e20, float("inf"), float("-inf"), "", "a",
               "ñ", "ñandú", ".", "0", "e", "+", "Inf", "A\0b", "\0", "😀a", b"", b"a", b"\xc3\xb1", b"0"]
    formatos = ["%s", "%d", "%.2f", "%,d", "%q", "%%", "%5.1f|%s"]
    casos = [("instr", x, y) for x in valores for y in valores]
    casos += [(f, x, y) for f in ("printf", "format") for x in formatos + valores for y in valores]
    with (closing(sqlite3.connect(":memory:")) as suya, closing(sqlite3.connect(":memory:")) as propia,
          closing(sqlite3.connect(":memory:")) as aparte):
        consola._asegurar(propia, consola._Vigilante(), aparte)
        for f, x, y in casos:
            orden = f"SELECT {f}(?, ?)", (x, y)
            assert propia.execute(*orden).fetchone() == suya.execute(*orden).fetchone(), (f, x, y)


def se_duplica(veces: int, primero: str, paso: str) -> str:
    """CTE que nombran dos veces al anterior: el programa crece al doble en cada paso."""
    ctes = [f"a0 AS ({primero})", *(f"a{i} AS ({paso.format(f'a{i - 1}')})" for i in range(1, veces + 1))]
    return f"WITH {', '.join(ctes)} SELECT * FROM a{veces}"


@pytest.mark.parametrize("orden", [
    se_duplica(39, "SELECT 1 x", "SELECT * FROM {0} UNION ALL SELECT * FROM {0}"),
    se_duplica(60, "SELECT bloque h FROM t_bloques", "SELECT h + h h FROM {0}"),
])
def test_tope_de_memoria(historico, orden) -> None:
    """Llegaban a varios gigas en segundos, y sin memoria la respuesta era un 500."""
    _, c = historico
    inicio = time.monotonic()
    assert rechazo(c, orden) == (422, "consulta_demasiado_compleja")
    assert time.monotonic() - inicio < consola.SEGUNDOS / 2
    assert filas(c, "SELECT count(*) FROM clases") == [[16]]


def test_tope_del_programa(historico) -> None:
    _, c = historico
    paso = "SELECT h + h h FROM {0}"  # con 16 pasos son 65 536 sumas, unos pocos MB
    assert rechazo(c, se_duplica(16, "SELECT bloque h FROM t_bloques", paso)) == (422, "consulta_demasiado_compleja")
    assert pedir(c, se_duplica(10, "SELECT bloque h FROM t_bloques", paso)).status_code == 200


def test_un_disco_lleno_no_es_una_base_danada() -> None:
    e = sqlite3.OperationalError("database or disk is full")
    e.sqlite_errorcode = sqlite3.SQLITE_FULL
    assert consola._Vigilante().error(e).cuerpo["codigo"] == "resultado_demasiado_grande"


def test_una_consulta_larga_no_detiene_a_los_demas(historico, monkeypatch) -> None:
    """Con los turnos llenos, lo demás responde; la cuarta consulta espera su turno con un 409."""
    _, c = historico
    monkeypatch.setattr(consola, "SEGUNDOS", 3)
    corriendo = threading.Semaphore(0)

    class Avisa(consola._Vigilante):
        def __init__(self) -> None:
            super().__init__()
            corriendo.release()

    monkeypatch.setattr(consola, "_Vigilante", Avisa)
    respuestas: list[tuple[int, str]] = []
    hilos = [threading.Thread(target=lambda: respuestas.append(rechazo(c, SIN_FIN))) for _ in range(consola.A_LA_VEZ)]
    for h in hilos:
        h.start()
    for _ in hilos:
        assert corriendo.acquire(timeout=2)  # las tres ya tienen su turno
    r = pedir(c, "SELECT 1")
    assert (r.status_code, r.json()["codigo"]) == (409, "consola_ocupada")
    assert c.get("/historico/cargas").status_code == 200
    assert not respuestas  # las tres seguían corriendo
    for h in hilos:
        h.join()
    assert respuestas == [(422, "tiempo_agotado")] * consola.A_LA_VEZ
    assert filas(c, "SELECT 1") == [[1]]  # los turnos se devuelven también con error


# --- Los valores ---


def test_valores_que_json_no_lleva(historico) -> None:
    _, c = historico
    assert filas(c, "SELECT x'00ff', 9e999, -9e999, CAST(x'61ff' AS TEXT), 9007199254740991, 9007199254740993, "
                    "NULL, 1.5, 'ñ', '<b>'") == [
        ["x'00ff'", "Inf", "-Inf", "a�", 9007199254740991, "9007199254740993", None, 1.5, "ñ", "<b>"]]


# --- Quién puede, y qué queda escrito ---


def test_solo_para_administradores(tmp_path) -> None:
    app = crear_app(tmp_path / "e", tmp_path / "bd")
    lector, nadie = ingresar(app, "lector"), TestClient(app, base_url="https://testserver")
    for c, estado in ((lector, 403), (nadie, 401)):
        assert pedir(c, "SELECT 1").status_code == estado
        assert c.get("/historico/esquema").status_code == estado
    assert not (tmp_path / "bd" / "datos.db").exists()


def test_nada_en_los_registros(historico, caplog, monkeypatch) -> None:
    _, c = historico
    caplog.set_level(logging.DEBUG)
    monkeypatch.setattr(consola, "SEGUNDOS", 0.2)
    for orden in ("SELECT '11.111.111-1', nombre FROM profesores", "SELECT '11.111.111-1' FROM nada",
                  "DELETE FROM t_clases WHERE paralelo = '11.111.111-1'", "SELECT 11.111.111-1",
                  SIN_FIN + " WHERE n <> '11.111.111-1'"):
        pedir(c, orden)
    assert "111" not in caplog.text and "ANA PEREZ" not in caplog.text


def test_una_base_danada_es_un_500(tmp_path) -> None:
    carpeta_bd(tmp_path).mkdir()
    ruta_base(tmp_path).write_bytes(b"esto no es una base" * 100)
    c = cliente(tmp_path)
    assert rechazo(c, "SELECT 1") == (500, "historico_ilegible")
    assert c.get("/historico/esquema").status_code == 200  # no abre la base


def test_una_pagina_danada_es_un_500(historico) -> None:
    carpeta, c = historico
    (raiz,), = sql(carpeta, "SELECT rootpage FROM sqlite_schema WHERE name = 't_salas'")
    (pagina,), = sql(carpeta, "PRAGMA page_size")
    con = sqlite3.connect(ruta_base(carpeta))
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    con.close()
    with ruta_base(carpeta).open("r+b") as f:
        f.seek((raiz - 1) * pagina)
        f.write(b"\xff" * pagina)
    assert rechazo(c, "SELECT * FROM salas") == (500, "historico_ilegible")


# --- El esquema ---


def test_el_esquema_describe_toda_la_base(historico) -> None:
    carpeta, c = historico
    vistas = {v["nombre"]: v for v in c.get("/historico/esquema").json()["vistas"]}
    assert set(vistas) == set(objetos(carpeta, "view"))
    assert {f"t_{v}" for v in vistas} == set(objetos(carpeta, "table"))
    for nombre, vista in vistas.items():
        columnas = dict(sql(carpeta, "SELECT name, type FROM pragma_table_info(?)", nombre))
        assert vista["queEs"] and [x["nombre"] for x in vista["columnas"]] == list(columnas)
        for x in vista["columnas"]:
            assert x["queEs"] and (x["unidad"] is not None) == (columnas[x["nombre"]] in ("INTEGER", "REAL")), x
        de_la_tabla = {n for (n,) in sql(carpeta, "SELECT name FROM pragma_table_info(?)", f"t_{nombre}")}
        assert de_la_tabla - set(columnas) <= {"carga", "vigente"}
        assert pedir(c, f"SELECT * FROM {nombre}").json()["columnas"] == list(columnas)
