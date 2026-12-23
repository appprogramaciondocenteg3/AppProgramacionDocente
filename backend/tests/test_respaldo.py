"""El respaldo del servidor, ``deploy/respaldo.py`` (Sesión Respaldo, specs/respaldo/SPEC.md)."""

from __future__ import annotations

import gzip
import importlib.util
import sqlite3
import stat
import threading
from contextlib import closing
from datetime import datetime, timedelta

import pytest

from app.carpetas import REPOSITORIO
from app.cuentas.base import Base as BaseCuentas
from app.cuentas.servicio import Cuentas
from app.escenarios.almacen import Almacen
from app.historico.base import Base as BaseHistorico
from apoyo_escenario import CLAVE, crear_b, ingresar, predecir
from app.main import crear_app

_spec = importlib.util.spec_from_file_location("respaldo", REPOSITORIO / "deploy" / "respaldo.py")
respaldo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(respaldo)

AHORA = datetime(2027, 3, 31, 3, 47)


class Servidor:
    """Las tres carpetas de un servidor, sin datos."""

    def __init__(self, raiz) -> None:
        self.escenarios, self.bases, self.respaldos = raiz / "escenarios", raiz / "bases", raiz / "respaldos"
        self.escenarios.mkdir()
        self.bases.mkdir()

    def crear(self, ahora=AHORA, bases=True):
        return respaldo.crear(self.escenarios, self.bases if bases else None, self.respaldos, 30, ahora)

    def nombres(self) -> list[str]:
        return sorted(p.name for p in self.respaldos.iterdir())


@pytest.fixture
def servidor(tmp_path):
    return Servidor(tmp_path)


def base(ruta, filas=3) -> None:
    with closing(sqlite3.connect(ruta)) as con, con:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("CREATE TABLE t (n INTEGER)")
        con.executemany("INSERT INTO t VALUES (?)", [(n,) for n in range(filas)])


def test_respalda_mientras_la_app_escribe_y_la_app_lee_lo_restaurado(servidor, tmp_path) -> None:
    app = crear_app(servidor.escenarios, servidor.bases)
    c = ingresar(app)
    url = crear_b(c)
    assert predecir(c, url, 1).status_code == 200
    with BaseHistorico(servidor.bases).leer():  # crea datos.db
        pass
    almacen, cuentas = Almacen(servidor.escenarios), Cuentas(servidor.bases)
    ide = url.rsplit("/", 1)[1]
    escenario = almacen.obtener(ide)
    parar, escritos, errores = threading.Event(), [0, 0], []

    def guardar() -> None:
        while not parar.is_set():
            almacen.guardar(escenario)
            escritos[0] += 1

    def crear_cuentas() -> None:
        while not parar.is_set():
            cuentas.crear(f"lector{escritos[1]}@ejemplo.invalid", "lector", CLAVE, debe_cambiar=False)
            escritos[1] += 1

    def correr(f) -> None:
        try:
            f()
        except Exception as e:  # noqa: BLE001
            errores.append(e)

    hilos = [threading.Thread(target=correr, args=(f,)) for f in (guardar, crear_cuentas)]
    for h in hilos:
        h.start()
    try:
        hechos = [servidor.crear(AHORA + timedelta(minutes=n)) for n in range(5)]
    finally:
        parar.set()
        for h in hilos:
            h.join()
    assert not errores and min(escritos) > 0
    for archivo, resultado in hechos:
        assert resultado == (1, 2, []) and "incompleto" not in archivo.name

    destino = tmp_path / "restaurado"
    assert respaldo.restaurar(hechos[-1][0], destino) == (1, 2, [])
    assert Almacen(destino / "escenarios").obtener(ide).a_json() == escenario.a_json()
    with BaseCuentas(destino / "bases").leer() as con:
        assert con.execute("SELECT count(*) FROM cuentas").fetchone()[0] >= 1
    with BaseHistorico(destino / "bases").leer() as con:
        assert con.execute("SELECT count(*) FROM t_cargas").fetchone()[0] == 0
    # Con la carpeta restaurada en uso, se entra con la misma cuenta y se abre el mismo escenario.
    assert ingresar(crear_app(destino / "escenarios", destino / "bases")).get(url).status_code == 200


def test_copia_lo_que_esta_en_el_wal_y_cualquier_base(servidor, tmp_path) -> None:
    base(servidor.bases / "otra.sqlite")
    (servidor.bases / "notas.txt").write_text("no es una base")
    with closing(sqlite3.connect(servidor.bases / "otra.sqlite")) as con:
        con.execute("PRAGMA wal_autocheckpoint=0")
        con.execute("INSERT INTO t VALUES (99)")
        con.commit()  # queda solo en el -wal mientras esta conexión siga abierta
        assert (servidor.bases / "otra.sqlite-wal").stat().st_size > 0
        archivo, resultado = servidor.crear()
    assert resultado == (0, 1, [])
    respaldo.restaurar(archivo, tmp_path / "r")
    assert [p.name for p in (tmp_path / "r" / "bases").iterdir()] == ["otra.sqlite"]
    with closing(sqlite3.connect(tmp_path / "r" / "bases" / "otra.sqlite")) as con:
        assert con.execute("SELECT max(n) FROM t").fetchone()[0] == 99


def test_sin_bases_sigue_con_los_escenarios(servidor) -> None:
    (servidor.escenarios / f"{'a' * 32}.json").write_text("{}")
    (servidor.escenarios / f"{'a' * 32}-x.tmp").write_text("a medias")
    assert servidor.crear()[1] == (1, 0, [])  # vacía
    assert servidor.crear(AHORA + timedelta(minutes=1), bases=False)[1] == (1, 0, [])  # sin BD_RUTA
    servidor.bases.rmdir()
    assert servidor.crear(AHORA + timedelta(minutes=2))[1] == (1, 0, [])  # no existe


def test_una_falla_no_frena_lo_demas(servidor) -> None:
    (servidor.escenarios / f"{'a' * 32}.json").write_text("{}")
    (servidor.escenarios / f"{'b' * 32}.json").write_text('{"a medi')
    base(servidor.bases / "buena.db")
    (servidor.bases / "mala.db").write_bytes(b"SQLite format 3\0" + b"basura" * 999)
    archivo, (escenarios, bases, problemas) = servidor.crear()
    assert archivo.name == "respaldo-2027-03-31-034700-incompleto.tar.gz"
    assert (escenarios, bases) == (2, 1) and len(problemas) == 2
    assert "b" * 32 in problemas[0] and "bases/mala.db" in problemas[1]
    assert respaldo.comprobar(archivo)[2] == problemas


def test_comprobar_nota_un_respaldo_alterado_o_cortado(servidor) -> None:
    (servidor.escenarios / f"{'a' * 32}.json").write_text('{"n": 1}')
    archivo, _ = servidor.crear()
    entero = archivo.read_bytes()
    archivo.write_bytes(gzip.compress(gzip.decompress(entero).replace(b'{"n": 1}', b'{"n": 2}')))
    assert respaldo.comprobar(archivo)[2] == [f"escenarios/{'a' * 32}.json: no es igual al que se respaldó"]
    for malo in (entero[: len(entero) // 2], b"", b"no es un tar"):
        archivo.write_bytes(malo)
        with pytest.raises(respaldo.ErrorRespaldo, match="no se puede leer"):
            respaldo.comprobar(archivo)
    assert servidor.nombres() == [archivo.name]  # no quedan carpetas temporales


def test_borra_a_los_30_dias(servidor) -> None:
    for dias in (31, 30, 29, 0):
        servidor.crear(AHORA - timedelta(days=dias))
    (servidor.respaldos / "ajeno.txt").write_text("no es un respaldo")
    servidor.crear(AHORA + timedelta(hours=1))
    assert [n[9:19] for n in servidor.nombres()[1:]] == ["2027-03-02", "2027-03-31", "2027-03-31"]


def test_el_ultimo_completo_no_se_borra(servidor) -> None:
    viejo, _ = servidor.crear(AHORA - timedelta(days=40))
    (servidor.bases / "mala.db").write_bytes(b"no es una base" * 99)
    incompleto, _ = servidor.crear()
    assert servidor.nombres() == sorted([viejo.name, incompleto.name])
    (servidor.bases / "mala.db").unlink()
    completo, _ = servidor.crear(AHORA + timedelta(days=1))
    assert servidor.nombres() == sorted([incompleto.name, completo.name])


def test_si_no_se_lee_lo_recien_hecho_no_queda_ni_borra(servidor, monkeypatch) -> None:
    viejo, _ = servidor.crear(AHORA - timedelta(days=40))
    monkeypatch.setattr(respaldo, "_extraer", lambda *_: (0, 0, ["algo: falta"]))
    with pytest.raises(respaldo.ErrorRespaldo, match="algo: falta"):
        servidor.crear()
    assert servidor.nombres() == [viejo.name]


def test_permisos_y_restos_de_una_corrida_anterior(servidor, tmp_path) -> None:
    servidor.respaldos.mkdir(mode=0o755)
    (servidor.respaldos / ".en-curso-viejo").mkdir()
    base(servidor.bases / "app.db")
    archivo, _ = servidor.crear()
    assert servidor.nombres() == [archivo.name]
    respaldo.restaurar(archivo, tmp_path / "r")

    def permisos(p) -> int:
        return stat.S_IMODE(p.stat().st_mode)

    assert permisos(servidor.respaldos) == permisos(tmp_path / "r") == permisos(tmp_path / "r" / "bases") == 0o700
    assert permisos(archivo) == permisos(tmp_path / "r" / "bases" / "app.db") == 0o600


def test_se_niega_dentro_del_repositorio_y_sobre_una_carpeta_con_algo(servidor, tmp_path) -> None:
    dentro = REPOSITORIO / "respaldos-de-prueba"
    with pytest.raises(respaldo.ErrorRespaldo, match="dentro del repositorio"):
        respaldo.crear(servidor.escenarios, None, dentro, 30, AHORA)
    archivo, _ = servidor.crear()
    with pytest.raises(respaldo.ErrorRespaldo, match="dentro del repositorio"):
        respaldo.restaurar(archivo, dentro)
    assert not dentro.exists()
    (tmp_path / "con-algo").mkdir()
    (tmp_path / "con-algo" / "x").write_text("x")
    with pytest.raises(respaldo.ErrorRespaldo, match="no está vacía"):
        respaldo.restaurar(archivo, tmp_path / "con-algo")
    assert (tmp_path / "con-algo" / "x").read_text() == "x"


def test_el_comando(servidor, monkeypatch, capsys, tmp_path) -> None:
    for variable, carpeta in (("ESCENARIOS_DIR", servidor.escenarios), ("BD_RUTA", servidor.bases),
                              ("RESPALDOS_DIR", servidor.respaldos)):
        monkeypatch.setenv(variable, str(carpeta))
    base(servidor.bases / "app.db")
    assert respaldo.main(["estado"]) == 0 and "NINGUNO" in capsys.readouterr().out
    assert respaldo.main(["comprobar"]) == 1 and "todavía no hay" in capsys.readouterr().out
    assert respaldo.main(["crear"]) == 0
    assert "0 escenario(s) y 1 base(s)" in capsys.readouterr().out
    assert respaldo.main(["comprobar"]) == 0
    assert respaldo.main(["restaurar", str(respaldo.listar(servidor.respaldos)[0][2]), str(tmp_path / "r")]) == 0
    capsys.readouterr()
    assert respaldo.main(["estado"]) == 0
    assert "ATRASADO" not in (salida := capsys.readouterr().out) and "hay 1" in salida
    assert "ATRASADO" in respaldo._estado(servidor.respaldos, datetime.now() + timedelta(days=2, hours=1))
    (servidor.bases / "mala.db").write_bytes(b"x" * 99)
    primero = respaldo.listar(servidor.respaldos)[0][2]
    primero.rename(primero.with_name("respaldo-2020-01-01-034700.tar.gz"))  # dos en un segundo chocarían
    assert respaldo.main(["crear"]) == 1 and "ERROR: bases/mala.db" in capsys.readouterr().out
    assert respaldo.main(["estado"]) == 0 and "INCOMPLETO" in capsys.readouterr().out
    for malos in ([], ["otro"], ["crear", "x"], ["restaurar", "x"]):
        assert respaldo.main(malos) == 2
