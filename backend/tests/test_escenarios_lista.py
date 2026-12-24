"""Listar y borrar escenarios, y quién lo hizo (Sesión BD6, specs/escenarios-lista/SPEC.md)."""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import closing
from pathlib import Path

import pytest

from apoyo_escenario import carpeta_bd, cliente, crear_b, ingresar, predecir
from apoyo_historico import archivado, archivar, crear, objetos, ruta_base, sql, todas_las_celdas
from apoyo_importacion import planilla_minima
from app.cuentas import base as base_cuentas
from app.cuentas.servicio import Cuentas
from app.escenarios import almacen as modulo
from app.escenarios.lista import del_comienzo
from app.escenarios.modelo import FORMATO

ADMIN = "administrador@ejemplo.invalid"


def ide(url: str) -> str:
    return url.rsplit("/", 1)[1]


def archivo(carpeta: Path, url: str) -> Path:
    return carpeta / f"{ide(url)}.json"


def lista(c) -> list[dict]:
    r = c.get("/escenarios")
    assert r.status_code == 200, r.text
    return r.json()["escenarios"]


def borrar(c, url: str, version: int = 1, confirmar: str | None = "true"):
    return c.delete(url, params={"version": version, **({} if confirmar is None else {"confirmar": confirmar})})


def error(r, estado: int, codigo: str) -> None:
    assert (r.status_code, r.json()["codigo"]) == (estado, codigo), r.text
    assert r.json()["mensaje"]


def acciones(c) -> list[tuple]:
    return [(a["persona"], a["accion"], a["escenarioId"], a["version"], a["carga"], a["periodo"])
            for a in c.get("/acciones").json()["acciones"]]


def con_orden_antiguo(p: Path) -> None:
    """Como se guardaba antes de esta sesión: ``prediccion`` después de ``importacion``."""
    d = json.loads(p.read_text(encoding="utf-8"))
    claves = ("formato", "id", "version", "creado", "actualizado", "configuracion", "importacion", "prediccion",
              "fotografia", "edicion")
    assert set(claves) == set(d)
    p.write_text(json.dumps({k: d[k] for k in claves}, separators=(",", ":")), encoding="utf-8")


def poner_fecha(p: Path, creado: str) -> None:
    d = json.loads(p.read_text(encoding="utf-8"))
    d["creado"] = creado
    p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")


# --- La lista ---


def test_sin_escenarios(tmp_path) -> None:
    c = cliente(tmp_path)
    assert c.get("/escenarios").json() == {"escenarios": [], "ilegibles": 0}
    assert not ruta_base(tmp_path).exists()


def test_varios_escenarios(tmp_path) -> None:
    c = cliente(tmp_path)
    a, b, d = crear_b(c), crear(c, planilla_minima()), crear_b(c)
    assert predecir(c, a, 1).status_code == 200
    for periodo in ("2026-2", "2027-1", "2026-2"):
        archivado(c, b, periodo=periodo)
    for url, dia in ((a, 1), (b, 3), (d, 2)):
        poner_fecha(archivo(tmp_path, url), f"2026-12-0{dia}T10:00:00+00:00")
    c = cliente(tmp_path)
    vistos = lista(c)
    assert [(e["escenarioId"], e["version"], e["conPrediccion"]) for e in vistos] == [
        (ide(b), 1, False), (ide(d), 1, False), (ide(a), 2, True)]
    assert vistos[0]["archivado"] == [{"carga": 2, "periodo": "2027-1", "vigente": True, "version": 1},
                                      {"carga": 3, "periodo": "2026-2", "vigente": True, "version": 1},
                                      {"carga": 1, "periodo": "2026-2", "vigente": False, "version": 1}]
    assert vistos[1]["archivado"] == vistos[2]["archivado"] == []
    abierto = c.get(a).json()
    assert {k: vistos[2][k] for k in ("creado", "actualizado")} == {k: abierto[k] for k in ("creado", "actualizado")}


def test_se_lista_leyendo_solo_el_comienzo(tmp_path, monkeypatch) -> None:
    c = cliente(tmp_path)
    urls = [crear_b(c), crear_b(c)]
    predecir(c, urls[0], 1)
    for u, con_prediccion in zip(urls, (True, False), strict=True):
        with archivo(tmp_path, u).open("rb") as f:
            r = del_comienzo(f.read(modulo.LARGO))
        assert r is not None and (r.id, r.con_prediccion) == (ide(u), con_prediccion)

    def no(_):
        raise AssertionError("se leyó un archivo entero")

    monkeypatch.setattr(modulo, "del_archivo", no)
    assert len(lista(cliente(tmp_path))) == 2


def test_uno_con_el_orden_antiguo_se_lee_entero_una_vez(tmp_path, monkeypatch) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    predecir(c, url, 1)
    antes = lista(c)
    con_orden_antiguo(archivo(tmp_path, url))
    guardado = archivo(tmp_path, url).read_bytes()
    enteros = []
    leer = modulo.del_archivo
    monkeypatch.setattr(modulo, "del_archivo", lambda x: enteros.append(1) or leer(x))
    c = cliente(tmp_path)
    assert lista(c) == lista(c) == antes and len(enteros) == 1
    assert archivo(tmp_path, url).read_bytes() == guardado  # listar no reescribe nada
    assert c.patch(f"{url}/configuracion", json={"version": 2, "horasPorBloque": 1.5}).status_code == 200
    assert lista(c)[0]["version"] == 3 and len(enteros) == 1


def test_el_formato_no_cambia(tmp_path) -> None:
    c = cliente(tmp_path)
    d = json.loads(archivo(tmp_path, crear_b(c)).read_text(encoding="utf-8"))
    assert d["formato"] == FORMATO == 2
    assert list(d)[:6] == ["formato", "id", "version", "creado", "actualizado", "prediccion"]


def test_archivos_que_no_son_un_escenario(tmp_path, caplog) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    (tmp_path / f"{'0' * 32}.json").write_bytes(b'{"AAA1001, BBB2002\xff"')
    (tmp_path / f"{'1' * 32}.json").write_bytes(archivo(tmp_path, url).read_bytes())  # el id es de otro
    (tmp_path / f"{'2' * 32}-x.tmp").write_text("x", encoding="utf-8")
    (tmp_path / "notas.json").write_text("{}", encoding="utf-8")
    r = c.get("/escenarios").json()
    assert ([e["escenarioId"] for e in r["escenarios"]], r["ilegibles"]) == ([ide(url)], 2)
    assert "0" * 32 in caplog.text and "AAA1001" not in caplog.text


def test_un_historico_danado_no_quita_la_lista(tmp_path) -> None:
    c = cliente(tmp_path)
    crear_b(c)
    ruta_base(tmp_path).write_bytes(b"esto no es una base de datos" * 100)
    assert [e["archivado"] for e in lista(c)] == [None]


def test_un_archivo_demasiado_anidado_no_bota_la_lista(tmp_path) -> None:
    """``json`` lanza ``RecursionError``, que no es un ``ValueError``."""
    c = cliente(tmp_path)
    url = crear_b(c)
    (tmp_path / f"{'0' * 32}.json").write_text("[" * 200_000, encoding="utf-8")
    r = c.get("/escenarios").json()
    assert ([e["escenarioId"] for e in r["escenarios"]], r["ilegibles"]) == ([ide(url)], 1)
    error(c.get(f"/escenarios/{'0' * 32}"), 500, "escenario_ilegible")


# --- Quién puede ---


def test_el_lector_lista_y_no_borra(tmp_path) -> None:
    admin = cliente(tmp_path)
    url = crear(admin)
    archivado(admin, url)
    lector = ingresar(admin.app, "lector")
    assert lector.get("/escenarios").json() == admin.get("/escenarios").json()
    assert ADMIN not in lector.get("/escenarios").text
    error(borrar(lector, url), 403, "sin_permiso")
    error(lector.delete("/historico/cargas/1", params={"confirmar": "true"}), 403, "sin_permiso")
    error(lector.get("/acciones"), 403, "sin_permiso")
    assert len(lista(admin)) == 1 and sql(tmp_path, "SELECT COUNT(*) FROM t_cargas") == [(1,)]


# --- Borrar ---


def test_no_borra_sin_la_version_ni_la_confirmacion(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    predecir(c, url, 1)
    antes = archivo(tmp_path, url).read_bytes()
    r = borrar(c, url, 1)
    error(r, 409, "version_desactualizada")
    assert r.json()["version"] == 2
    for confirmar in (None, "false"):
        r = borrar(c, url, 2, confirmar)
        error(r, 422, "falta_confirmar")
        assert "no se puede deshacer" in r.json()["mensaje"]
    error(c.delete(url, params={"confirmar": "true"}), 422, "pedido_mal_formado")
    assert archivo(tmp_path, url).read_bytes() == antes and acciones(c) == []


def test_no_borra_con_un_cambio_en_curso(tmp_path) -> None:
    a = modulo.Almacen(tmp_path)
    url = crear_b(cliente(tmp_path))
    with a.cambio(ide(url), 1), pytest.raises(modulo.ErrorEscenario) as e:
        a.borrar(ide(url), 1)
    assert e.value.cuerpo["codigo"] == "escenario_ocupado" and archivo(tmp_path, url).exists()
    a.borrar(ide(url), 1)
    assert not archivo(tmp_path, url).exists()


@pytest.mark.parametrize("malo", ["..%2Fotro", "%2e%2e%2f" + "a" * 32, "A" * 32, "a" * 31, "a" * 32 + "%0A", "..%5Cotro"])
def test_un_id_con_otra_forma_no_borra_nada(tmp_path, malo) -> None:
    carpeta = tmp_path / "escenarios"
    c = cliente(carpeta)
    crear_b(c)
    for p in (tmp_path / "otro.json", tmp_path / f"{'a' * 32}.json", tmp_path / "otro"):
        p.write_text("x", encoding="utf-8")
    antes = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.suffix == ".json" or p.name == "otro")
    assert borrar(c, f"/escenarios/{malo}").status_code == 404
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.suffix == ".json" or p.name == "otro") == antes
    assert acciones(c) == []


@pytest.mark.parametrize("forma", ["../{}", "sub/../../{}", "{carpeta}/{}"])
def test_un_id_que_sale_de_la_carpeta_no_llega_al_archivo(tmp_path, forma) -> None:
    """Sin pasar por la dirección, que ya frena las barras: directo al almacén y en el cuerpo de archivar. Afuera
    hay un escenario que se podría abrir y borrar: solo lo impide la validación del id."""
    carpeta = tmp_path / "escenarios"
    c = cliente(carpeta)
    url = crear(c)
    (carpeta / "sub").mkdir()
    malo = forma.format("a" * 32, carpeta=tmp_path)
    afuera = tmp_path / f"{'a' * 32}.json"
    afuera.write_text(json.dumps({**json.loads(archivo(carpeta, url).read_text(encoding="utf-8")), "id": malo},
                                 separators=(",", ":")), encoding="utf-8")
    with pytest.raises(modulo.ErrorEscenario) as e:
        modulo.Almacen(carpeta).borrar(malo, 1)
    assert e.value.estado == 404 and afuera.exists()
    r = c.post("/historico/cargas", json={"escenarioId": malo, "version": 1, "periodo": "2027-1"})
    error(r, 404, "escenario_no_encontrado")
    assert acciones(c) == []


def test_borrar_no_toca_lo_archivado(tmp_path) -> None:
    c = cliente(tmp_path)
    url, otro = crear(c), crear_b(c)
    archivado(c, url)
    antes = {t: sql(tmp_path, f"SELECT * FROM {t}") for t in objetos(tmp_path, "table")}
    assert c.get(url).status_code == 200  # queda en memoria
    r = borrar(c, url)
    assert (r.status_code, r.content) == (204, b"")
    for app in (c, cliente(tmp_path)):  # también tras reiniciar
        error(app.get(url), 404, "escenario_no_encontrado")
        assert [e["escenarioId"] for e in lista(app)] == [ide(otro)]
        assert app.get("/historico/cargas").json()["cargas"][0]["escenarioId"] == ide(url)
    assert {t: sql(tmp_path, f"SELECT * FROM {t}") for t in antes} == antes
    assert c.post("/historico/consola", json={"sql": "SELECT periodo FROM cargas"}).json()["filas"] == [["2027-1"]]
    error(borrar(c, url), 404, "escenario_no_encontrado")
    assert acciones(c)[0] == (ADMIN, "borrar_escenario", ide(url), 1, None, None) and len(acciones(c)) == 2


def test_quien_lo_tenia_abierto_no_lo_revive(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    predecir(c, url, 1)
    assert borrar(ingresar(c.app, correo="otra@ejemplo.invalid"), url, 2).status_code == 204
    for r in (c.get(url), c.get(f"{url}/prediccion"), predecir(c, url, 2),
              c.patch(f"{url}/configuracion", json={"version": 2, "usarBusquedaLocal": False}), archivar(c, url, 2)):
        error(r, 404, "escenario_no_encontrado")
        assert "lo haya borrado" in r.json()["mensaje"]
    assert list(tmp_path.glob("*.json")) == []


def test_borrar_y_cambiar_a_la_vez(tmp_path) -> None:
    """Gane quien gane, o el cambio quedó y no se borró, o se borró y el archivo no reaparece."""
    c = cliente(tmp_path)
    for _ in range(8):
        url, salidas = crear_b(c), {}
        barrera = threading.Barrier(2)

        def correr(nombre, pedido):
            barrera.wait()
            salidas[nombre] = pedido().status_code

        hilos = [threading.Thread(target=correr, args=x) for x in (
            ("borrar", lambda u=url: borrar(c, u)),
            ("cambiar", lambda u=url: c.patch(f"{u}/configuracion", json={"version": 1, "horasPorBloque": 2})))]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        existe = archivo(tmp_path, url).exists()
        assert (salidas["borrar"] == 204) == (not existe), salidas
        assert salidas["borrar"] in (204, 409) and salidas["cambiar"] in (200, 404, 409)
        assert not (salidas["cambiar"] == 200 and salidas["borrar"] == 204), salidas


def test_un_disco_que_no_deja_borrar(tmp_path, monkeypatch) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)

    def lanza(*_, **__):
        raise PermissionError("no se puede")

    with monkeypatch.context() as m:
        m.setattr(modulo.Path, "unlink", lanza)
        r = borrar(c, url)
    error(r, 500, "no_se_pudo_borrar")
    assert "no se puede" not in r.text and str(tmp_path) not in r.text
    assert c.get(url).status_code == 200 and acciones(c) == []
    assert borrar(c, url).status_code == 204


# --- Quién lo hizo ---


def test_cada_accion_queda_con_su_persona(tmp_path) -> None:
    ana = cliente(tmp_path)
    eva = ingresar(ana.app, correo="eva@ejemplo.invalid")
    url = crear(ana)
    archivado(ana, url)
    assert eva.delete("/historico/cargas/1", params={"confirmar": "true"}).status_code == 200
    assert borrar(eva, url).status_code == 204
    eva_ = "eva@ejemplo.invalid"
    assert acciones(ana) == [(eva_, "borrar_escenario", ide(url), 1, None, None),
                             (eva_, "quitar_carga", ide(url), 1, 1, "2027-1"),
                             (ADMIN, "archivar", ide(url), 1, 1, "2027-1")]
    assert not any("ejemplo.invalid" in x for x in todas_las_celdas(tmp_path))


def test_lo_que_falla_no_queda_anotado(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c)
    error(archivar(c, url, 9), 409, "version_desactualizada")
    error(archivar(c, url, periodo="2027"), 422, "periodo_invalido")
    error(c.delete("/historico/cargas/7", params={"confirmar": "true"}), 404, "carga_no_encontrada")
    assert acciones(c) == []


def cortar_app(monkeypatch, orden: str) -> None:
    """Falla la orden de ``app.db`` que empieza por ``orden``."""
    class Cortada(sqlite3.Connection):
        def execute(self, texto, *args):
            if texto.startswith(orden) and (orden != "COMMIT" or self.in_transaction and self.total_changes):
                raise sqlite3.OperationalError("puesto por la prueba")
            return super().execute(texto, *args)

    conectar = sqlite3.connect
    monkeypatch.setattr(sqlite3, "connect", lambda ruta, *a, **o: conectar(
        ruta, *a, **o, **({"factory": Cortada} if "app.db" in str(ruta) else {})))


def test_si_no_se_puede_anotar_no_se_hace(tmp_path, monkeypatch) -> None:
    c = cliente(tmp_path)
    url = crear(c)
    archivado(c, url)
    with monkeypatch.context() as m:
        cortar_app(m, "INSERT INTO acciones")
        for r in (borrar(c, url), archivar(c, url), c.delete("/historico/cargas/1", params={"confirmar": "true"})):
            error(r, 500, "cuentas_ilegibles")
    assert len(lista(c)) == 1 and sql(tmp_path, "SELECT id, vigente FROM t_cargas") == [(1, 1)]
    assert len(acciones(c)) == 1


def test_si_falla_al_confirmar_lo_dice(tmp_path, monkeypatch, caplog) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    with monkeypatch.context() as m:
        cortar_app(m, "COMMIT")
        r = borrar(c, url)
    error(r, 500, "accion_sin_registro")
    assert "La acción se hizo" in r.json()["mensaje"]
    assert lista(c) == [] and acciones(c) == []
    assert ide(url) in caplog.text and ADMIN not in caplog.text


def test_app_db_pasa_de_la_version_2_a_la_de_ahora(tmp_path, monkeypatch) -> None:
    with monkeypatch.context() as m:
        m.setattr(base_cuentas, "_VERSIONES", base_cuentas._VERSIONES[:2])
        Cuentas(carpeta_bd(tmp_path)).crear("ana@ejemplo.invalid", "administrador", "clave-inventada-1")
        with closing(sqlite3.connect(carpeta_bd(tmp_path) / "app.db")) as con, con:
            con.execute("INSERT INTO gasto_ia VALUES ('2026-12', 5, 1)")
            assert con.execute("PRAGMA user_version").fetchone() == (2,)
    c = cliente(tmp_path)
    assert acciones(c) == []
    with closing(sqlite3.connect(carpeta_bd(tmp_path) / "app.db")) as con:
        assert con.execute("PRAGMA user_version").fetchone() == (len(base_cuentas._VERSIONES),)
        assert con.execute("SELECT * FROM gasto_ia").fetchall() == [("2026-12", 5, 1)]
        assert ("ana@ejemplo.invalid",) in con.execute("SELECT correo FROM cuentas").fetchall()
