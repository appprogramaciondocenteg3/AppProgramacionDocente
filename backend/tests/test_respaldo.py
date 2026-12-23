"""El respaldo del servidor, ``deploy/respaldo.py`` (Sesión Respaldo, specs/respaldo/SPEC.md)."""

from __future__ import annotations

import gzip
import importlib.util
import os
import shutil
import sqlite3
import stat
import subprocess
import tarfile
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
    assert respaldo.comprobar(archivo, servidor.respaldos)[2] == problemas


def test_comprobar_nota_un_respaldo_alterado_o_cortado(servidor) -> None:
    (servidor.escenarios / f"{'a' * 32}.json").write_text('{"n": 1}')
    archivo, _ = servidor.crear()
    entero = archivo.read_bytes()
    archivo.write_bytes(gzip.compress(gzip.decompress(entero).replace(b'{"n": 1}', b'{"n": 2}')))
    assert respaldo.comprobar(archivo, servidor.respaldos)[2] == [f"escenarios/{'a' * 32}.json: no es igual al que se respaldó"]
    for malo in (entero[: len(entero) // 2], b"", b"no es un tar"):
        archivo.write_bytes(malo)
        with pytest.raises(respaldo.ErrorRespaldo, match="no se puede leer"):
            respaldo.comprobar(archivo, servidor.respaldos)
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
    otro, _ = servidor.crear(AHORA - timedelta(days=41))
    viejo = otro.with_name("respaldo-2027-02-19-034700.tar.gz")  # dos vencidos: crear() habría borrado el primero
    shutil.copy(otro, viejo)
    monkeypatch.setattr(respaldo, "_extraer", lambda *_: (0, 0, ["algo: falta"]))
    with pytest.raises(respaldo.ErrorRespaldo, match="algo: falta"):
        servidor.crear()
    assert servidor.nombres() == [otro.name, viejo.name]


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


# ---- De la revisión (specs/respaldo/SPEC.md, «Revisión») ----

def test_un_archivo_raro_no_frena_el_respaldo(servidor, tmp_path) -> None:
    raro = os.fsdecode(b"\xff.json")
    try:
        (servidor.escenarios / raro).write_text("{}")
    except OSError:
        pytest.skip("este sistema de archivos solo acepta nombres UTF-8")
    archivo, resultado = servidor.crear()
    assert resultado == (1, 0, [])
    respaldo.restaurar(archivo, tmp_path / "r")
    assert (tmp_path / "r" / "escenarios" / raro).read_text() == "{}"
    (servidor.escenarios / "hondo.json").write_text("[" * 200_000)  # json.loads: RecursionError
    _, (escenarios, _, problemas) = servidor.crear(AHORA + timedelta(minutes=1))
    assert escenarios == 2 and problemas == ["escenarios/hondo.json: no es un JSON válido (se copió igual)"]


def test_lo_que_deberia_ser_un_archivo_y_no_lo_es_queda_como_falla(servidor, tmp_path) -> None:
    (servidor.escenarios / "a.json").symlink_to(tmp_path / "no-existe")
    (servidor.bases / "app.db").symlink_to(tmp_path / "no-existe")
    (servidor.bases / "datos.db").write_bytes(b"")  # para SQLite, 0 bytes es una base válida
    archivo, resultado = servidor.crear()
    assert "incompleto" in archivo.name
    assert resultado == (0, 0, ["escenarios/a.json: no es un archivo", "bases/app.db: no es un archivo",
                                "bases/datos.db: está vacía, sin ninguna tabla"])


def test_una_base_con_claves_sin_destino_se_copia_igual(servidor, tmp_path) -> None:
    with closing(sqlite3.connect(servidor.bases / "app.db")) as con:
        con.executescript("CREATE TABLE a (n INTEGER PRIMARY KEY); CREATE TABLE b (a REFERENCES a (n));"
                          "INSERT INTO b VALUES (9);")
    archivo, resultado = servidor.crear()
    problema = "bases/app.db: tiene claves foráneas sin destino (se copió igual)"
    assert "incompleto" in archivo.name and resultado == (0, 1, [problema])
    assert respaldo.restaurar(archivo, tmp_path / "r") == (0, 1, [problema])


def test_nombres_raros_en_la_carpeta_de_los_respaldos(servidor) -> None:
    vencido, _ = servidor.crear(AHORA - timedelta(days=40))
    raros = ["respaldo-2020-01-01-000000.tar.gz", "respaldo-2026-99-99-999999.tar.gz"]
    (servidor.respaldos / raros[0]).mkdir()
    (servidor.respaldos / raros[1]).write_text("una fecha que no existe")
    nuevo, _ = servidor.crear()
    assert servidor.nombres() == sorted([*raros, nuevo.name]) and not vencido.exists()
    assert [p for *_, p in respaldo.listar(servidor.respaldos)] == [nuevo]


def test_uno_con_fecha_futura_no_deja_borrar_el_ultimo_completo(servidor) -> None:
    servidor.crear(datetime(2099, 1, 1))
    viejo, _ = servidor.crear(AHORA - timedelta(days=40))
    (servidor.bases / "mala.db").write_bytes(b"no es una base" * 99)
    servidor.crear()
    assert viejo.exists()
    assert "FECHA FUTURA" in respaldo._estado(servidor.respaldos, AHORA)


def test_el_estado_dice_cual_es_el_ultimo_completo(servidor) -> None:
    (servidor.bases / "mala.db").write_bytes(b"no es una base" * 99)
    servidor.crear(AHORA - timedelta(days=2))
    assert "el último completo: NO HAY" in respaldo._estado(servidor.respaldos, AHORA)
    (servidor.bases / "mala.db").rename(servidor.bases / "mala.txt")
    servidor.crear(AHORA - timedelta(days=1))
    (servidor.bases / "mala.txt").rename(servidor.bases / "mala.db")
    servidor.crear()
    assert "el último completo: es del 2027-03-30" in respaldo._estado(servidor.respaldos, AHORA)


def test_comprobar_nota_un_byte_cambiado_en_los_datos(servidor) -> None:
    (servidor.escenarios / "a.json").write_text(f'"{os.urandom(20_000).hex()}"')
    archivo, _ = servidor.crear()
    entero = archivo.read_bytes()
    for i in range(100, len(entero) * 9 // 10, len(entero) // 200):  # después solo queda el relleno del tar
        archivo.write_bytes(entero[:i] + bytes([entero[i] ^ 0x55]) + entero[i + 1:])
        try:
            assert respaldo.comprobar(archivo, servidor.respaldos)[2], i
        except respaldo.ErrorRespaldo:  # cualquier otra excepción (zlib.error) es un error del script
            pass


def test_comprobar_no_deja_nada_junto_al_archivo(servidor, tmp_path, monkeypatch) -> None:
    archivo, _ = servidor.crear()
    fuera = tmp_path / "otra"
    fuera.mkdir()
    shutil.copy(archivo, fuera)
    carpetas = []
    monkeypatch.setattr(respaldo, "_extraer", lambda _, destino: carpetas.append(destino.parent))
    respaldo.comprobar(fuera / archivo.name, servidor.respaldos)
    assert carpetas == [servidor.respaldos]


def test_los_temporales_son_solo_para_el_usuario(servidor, monkeypatch) -> None:
    base(servidor.bases / "app.db")
    vistos = []

    def mirar(ruta):
        temporal = ruta.parent
        vistos.append((stat.S_IMODE(temporal.stat().st_mode),
                       stat.S_IMODE((temporal / "respaldo.tar.gz").stat().st_mode)))

    monkeypatch.setattr(respaldo, "revisar_base", lambda ruta: mirar(ruta) if ruta.name == "base" else None)
    anterior = os.umask(0)
    try:
        servidor.crear()
    finally:
        os.umask(anterior)
    assert vistos == [(0o700, 0o600)]


def test_restaurar_avisa_si_no_hay_bases_y_exige_la_carpeta(servidor, tmp_path, monkeypatch, capsys) -> None:
    archivo, _ = servidor.crear()
    monkeypatch.setenv("RESPALDOS_DIR", str(servidor.respaldos))
    assert respaldo.main(["restaurar", str(archivo), str(tmp_path / "r")]) == 0
    assert "la app quedaría sin cuentas" in capsys.readouterr().out
    monkeypatch.setenv("RESPALDOS_DIR", "")
    assert respaldo.main(["estado"]) == 1 and "falta RESPALDOS_DIR" in capsys.readouterr().out


@pytest.fixture
def instalado(tmp_path):
    """Los scripts en un HOME temporal, con un ``crontab`` falso y el PATH mínimo de cron."""
    if not all(map(shutil.which, ("bash", "flock"))):
        pytest.skip("los scripts del servidor necesitan bash y flock")
    deploy = tmp_path / "repo" / "deploy"
    shutil.copytree(REPOSITORIO / "deploy", deploy, ignore=shutil.ignore_patterns("config.env", "__pycache__"))
    (tmp_path / "bin").mkdir()
    crontab = tmp_path / "bin" / "crontab"
    crontab.write_text('#!/bin/bash\n[ "$1" = -l ] && exec cat "$HOME/tareas"\n'
                       'cat > "$HOME/nuevas" && mv "$HOME/nuevas" "$HOME/tareas"\n')
    crontab.chmod(0o755)

    def correr(orden: str):
        return subprocess.run(["bash", "-c", orden], cwd=deploy, env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin"},
                              capture_output=True, text=True, timeout=60)

    return tmp_path, deploy, correr


def test_un_respaldo_imposible_no_frena_los_demas_scripts(instalado) -> None:
    raiz, deploy, correr = instalado
    (raiz / "archivo").write_text("")
    (deploy / "config.env").write_text('RESPALDOS_DIR="$HOME/archivo/respaldos"\n')
    r = correr("source ./comun.sh; echo sigue")  # lo primero que hacen iniciar.sh, actualizar.sh y estado.sh
    assert (r.returncode, r.stdout) == (0, "sigue\n"), r.stderr
    r = correr("./respaldar.sh")
    assert r.returncode == 1 and "ERROR" in r.stdout


def test_los_scripts_con_un_config_anterior(instalado) -> None:
    raiz, deploy, correr = instalado
    (deploy / "config.env").write_text("PUERTO=8080\nTUNEL=0\n")  # de antes de los respaldos
    ajenas = "5 5 * * * /otra/tarea\n@reboot x # claude-remote\n"
    (raiz / "tareas").write_text(ajenas)
    for _ in range(2):
        assert correr("./instalar-cron.sh").returncode == 0
    tareas = (raiz / "tareas").read_text()
    assert tareas.startswith(ajenas) and tareas.count("respaldar.sh") == 1
    datos = raiz / "programacion-docente-datos"
    r = correr("./respaldar.sh")
    assert r.returncode == 0 and "0 escenario(s) y 0 base(s)" in r.stdout, r.stdout + r.stderr
    assert r.stdout in (datos / "estado" / "respaldo.log").read_text()
    assert stat.S_IMODE((datos / "respaldos").stat().st_mode) == 0o700
    (datos / "bases" / "mala.db").write_bytes(b"secreto-inventado" * 99)
    r = correr("sleep 1; ./respaldar.sh")  # tee no esconde el error
    assert r.returncode == 1 and "secreto" not in r.stdout + (datos / "estado" / "respaldo.log").read_text()
    assert correr("./instalar-cron.sh --quitar").returncode == 0
    assert (raiz / "tareas").read_text() == ajenas


def test_comprobar_nota_lo_que_falta_y_lo_que_sobra(servidor) -> None:
    (servidor.escenarios / "a.json").write_text("{}")
    archivo, _ = servidor.crear()
    with tarfile.open(archivo) as tar:
        manifiesto = tar.extractfile("manifiesto.json").read()
    with tarfile.open(archivo, "w:gz") as tar:
        respaldo._agregar(tar, "escenarios/b.json", b"{}")
        respaldo._agregar(tar, "manifiesto.json", manifiesto)
    assert respaldo.comprobar(archivo, servidor.respaldos)[2] == [
        "escenarios/b.json: no está en el manifiesto", "escenarios/a.json: falta"]


def test_una_base_que_se_copia_pero_esta_danada_no_entra(servidor) -> None:
    ruta = servidor.bases / "app.db"
    with closing(sqlite3.connect(ruta)) as con, con:
        con.execute("CREATE TABLE t (x TEXT)")
        con.executemany("INSERT INTO t VALUES (?)", [("x" * 50,)] * 5000)
    ruta.write_bytes(ruta.read_bytes()[:-1000] + bytes(1000))  # el final de una página, en blanco
    assert servidor.crear()[1] == (0, 0, ["bases/app.db: está dañada (integrity_check)"])


def test_un_escenario_borrado_a_mitad_no_es_una_falla(servidor, monkeypatch) -> None:
    monkeypatch.setattr(respaldo, "_escenarios", lambda carpeta, _: [carpeta / "borrado.json"])
    assert servidor.crear()[1] == (0, 0, [])


def test_no_pisa_otro_respaldo_ni_acepta_un_plazo_de_cero(servidor, monkeypatch, capsys) -> None:
    archivo, _ = servidor.crear()
    antes = archivo.read_bytes()
    (servidor.escenarios / "a.json").write_text("{}")
    with pytest.raises(respaldo.ErrorRespaldo, match="ya existe"):
        servidor.crear()
    assert archivo.read_bytes() == antes and servidor.nombres() == [archivo.name]
    monkeypatch.setenv("RESPALDOS_DIR", str(servidor.respaldos))
    monkeypatch.setenv("ESCENARIOS_DIR", str(servidor.escenarios))
    monkeypatch.setenv("RESPALDOS_DIAS", "0")
    assert respaldo.main(["crear"]) == 1 and "RESPALDOS_DIAS" in capsys.readouterr().out
    assert servidor.nombres() == [archivo.name]


def test_restaurar_no_deja_una_carpeta_a_medias(servidor, tmp_path) -> None:
    base(servidor.bases / "app.db")
    archivo, _ = servidor.crear()
    destino = tmp_path / "r"
    destino.mkdir(mode=0o755)
    respaldo.restaurar(archivo, destino)
    assert stat.S_IMODE(destino.stat().st_mode) == 0o700
    with closing(sqlite3.connect(destino / "bases" / "app.db")) as con:
        assert con.execute("PRAGMA journal_mode").fetchone()[0] == "delete"  # un solo archivo, sin -wal
    archivo.write_bytes(archivo.read_bytes()[:-200])
    with pytest.raises(respaldo.ErrorRespaldo, match="no se puede leer"):
        respaldo.restaurar(archivo, tmp_path / "otra")
    assert not (tmp_path / "otra").exists()
