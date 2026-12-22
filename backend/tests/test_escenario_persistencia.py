"""Persistencia del escenario (D3/V-14; specs/escenario): archivo JSON, autoguardado y reinicio."""

from __future__ import annotations

import json
import logging
import os

import pytest

from apoyo_escenario import cliente, crear_b, importar, planilla_b, predecir
from apoyo_importacion import PLANILLA_A
from app.carpetas import REPOSITORIO
from app.escenarios import almacen as modulo
from app.escenarios.almacen import EN_MEMORIA, Almacen
from app.main import crear_app


def _todo(c, url):
    return [c.get(url + ruta).json() for ruta in ("", "/prediccion", "/fotografia")]


def test_reiniciar_recupera_la_version_y_las_cifras(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    assert predecir(c, url, 1).status_code == 200
    assert c.patch(f"{url}/configuracion", json={"version": 2, "usarBusquedaLocal": False}).status_code == 200
    antes = _todo(c, url)

    otra = cliente(tmp_path)  # una aplicación nueva, sin nada en memoria
    despues = _todo(otra, url)
    assert despues == antes
    # V-23 (Sesión 13g): B tiene un choque; en el modo antiguo, (5 + 7) / 9 y (4 + 7) / 9 (G-07 y G-06).
    assert despues[0]["version"] == 3 and despues[2]["fotografia"]["resumen"]["ventanasPorAlumno"] == 5 / 9
    # Y se sigue trabajando desde ahí, con las mismas cifras que sin reiniciar.
    r = otra.patch(f"{url}/configuracion", json={"version": 3, "usarBusquedaLocal": True})
    assert r.json()["version"] == 4 and r.json()["fotografia"]["resumen"]["ventanasPorAlumno"] == 4 / 9


def test_reiniciar_con_la_planilla_a(tmp_path) -> None:
    """Con listas, homologaciones, siglas con guion, servicio y componente G."""
    c = cliente(tmp_path)
    url = "/escenarios/" + importar(c, PLANILLA_A.read_bytes()).json()["escenarioId"]
    assert c.post(f"{url}/prediccion", json={"version": 1}).status_code == 200
    assert _todo(cliente(tmp_path), url) == _todo(c, url)


def test_la_fotografia_se_lee_y_no_se_recalcula(tmp_path, monkeypatch) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    predecir(c, url, 1)
    antes = _todo(c, url)

    def no(*_, **__):
        raise AssertionError("se recalculó la fotografía al leer")

    monkeypatch.setattr("app.escenarios.servicio.trabajo_inicial", no)
    monkeypatch.setattr("app.escenarios.servicio.generar_prediccion", no)
    assert _todo(cliente(tmp_path), url) == antes


def test_un_archivo_por_escenario_y_sin_temporales(tmp_path) -> None:
    c = cliente(tmp_path)
    urls = [crear_b(c), crear_b(c)]
    predecir(c, urls[0], 1)
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(u.rsplit("/", 1)[1] + ".json" for u in urls)
    d = json.loads((tmp_path / (urls[0].rsplit("/", 1)[1] + ".json")).read_text(encoding="utf-8"))
    assert (d["formato"], d["version"], d["prediccion"]["replicas"]) == (2, 2, 1)
    assert "PF1" not in json.dumps(d)


@pytest.mark.parametrize("falla", ["os.replace", "os.fsync"])
def test_si_el_disco_falla_queda_como_estaba(tmp_path, monkeypatch, falla) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    predecir(c, url, 1)
    antes = _todo(c, url)

    def lanza(*_):
        raise OSError("disco lleno")

    with monkeypatch.context() as m:
        m.setattr(modulo.os, falla.split(".")[1], lanza)
        r = predecir(c, url, 2, N_SIMULACIONES=2)
        assert r.status_code == 500 and r.json()["codigo"] == "no_se_pudo_guardar"
        assert "disco lleno" not in r.text and str(tmp_path) not in r.text
        assert _todo(c, url) == antes
    assert _todo(cliente(tmp_path), url) == antes
    assert len(list(tmp_path.iterdir())) == 1  # sin temporales
    assert predecir(c, url, 2).json()["version"] == 3


@pytest.mark.parametrize("funcion", ["fdopen", "fsync"])
@pytest.mark.parametrize("error", [OSError, MemoryError])
def test_ninguna_falla_deja_temporales(tmp_path, monkeypatch, funcion, error) -> None:
    """Revisión, H4: los temporales tienen datos reales."""
    c = cliente(tmp_path)
    url = crear_b(c)

    def lanza(*_, **__):
        raise error("falla")

    with monkeypatch.context() as m:
        m.setattr(modulo.os, funcion, lanza)
        assert predecir(c, url, 1).status_code == 500
    assert [p.suffix for p in tmp_path.iterdir()] == [".json"]
    assert predecir(c, url, 1).status_code == 200


def test_al_arrancar_borra_solo_sus_temporales(tmp_path) -> None:
    """Revisión, H4: si el proceso muere a media escritura, el temporal queda en la carpeta."""
    url = crear_b(cliente(tmp_path))
    huerfano = tmp_path / f"{url.rsplit('/', 1)[1]}-abc_12.tmp"
    ajenos = [tmp_path / "otro.tmp", tmp_path / "notas.txt"]
    for p in (huerfano, *ajenos):
        p.write_text("x", encoding="utf-8")
    c = cliente(tmp_path)
    assert not huerfano.exists() and all(p.exists() for p in ajenos)
    assert c.get(url).status_code == 200


def test_los_errores_500_quedan_en_el_registro(tmp_path, monkeypatch, caplog) -> None:
    """Revisión, H3: la causa va al registro del servidor, sin datos del escenario, y no a la respuesta."""
    c = cliente(tmp_path)
    url = crear_b(c)

    def lanza(*_):
        raise OSError("disco lleno")

    with caplog.at_level(logging.INFO, logger="app.escenarios"):
        assert predecir(c, url, 9).status_code == 409
        assert caplog.records == []  # un error del usuario no es una falla del servidor
        with monkeypatch.context() as m:
            m.setattr(modulo.os, "fsync", lanza)
            assert predecir(c, url, 1).status_code == 500
        for contenido in (b'{"AAA1001, BBB2002"', b'{"AAA1001, BBB2002\xff"'):  # el repr del segundo error trae los bytes
            (tmp_path / f"{'0' * 32}.json").write_bytes(contenido)
            assert c.get(f"/escenarios/{'0' * 32}").status_code == 500
    guardar, leer, _ = [r for r in caplog.records if r.name.startswith("app.escenarios")]
    assert guardar.levelno == leer.levelno == logging.ERROR
    assert "no_se_pudo_guardar" in guardar.getMessage() and "disco lleno" in guardar.getMessage()
    assert url in guardar.getMessage()
    assert "escenario_ilegible" in leer.getMessage() and "0" * 32 in leer.getMessage()
    assert "AAA1001" not in caplog.text


@pytest.mark.parametrize("contenido", [b"", b"{", b"[]", b'{"formato": 99}', b'{"formato": 1}', b'{"formato": 2}', b"\xff\xfe"])
def test_archivo_danado(tmp_path, contenido) -> None:
    id_ = "0" * 32
    (tmp_path / f"{id_}.json").write_bytes(contenido)
    r = cliente(tmp_path).get(f"/escenarios/{id_}")
    assert r.status_code == 500 and r.json()["codigo"] == "escenario_ilegible"
    assert (tmp_path / f"{id_}.json").read_bytes() == contenido  # no se toca


def test_archivo_con_otro_id(tmp_path) -> None:
    c = cliente(tmp_path)
    id_ = crear_b(c).rsplit("/", 1)[1]
    os.rename(tmp_path / f"{id_}.json", tmp_path / f"{'0' * 32}.json")
    assert cliente(tmp_path).get(f"/escenarios/{'0' * 32}").json()["codigo"] == "escenario_ilegible"


def test_la_memoria_tiene_tope(tmp_path) -> None:
    c = cliente(tmp_path)
    urls = [crear_b(c) for _ in range(EN_MEMORIA + 2)]
    assert all(c.get(u).status_code == 200 for u in urls)  # los que salieron se leen del disco
    a = Almacen(tmp_path)
    for u in urls:
        a.obtener(u.rsplit("/", 1)[1])
    assert len(a._memoria) == EN_MEMORIA


@pytest.mark.parametrize("carpeta", [REPOSITORIO, REPOSITORIO / "backend" / "escenarios",
                                     REPOSITORIO / "datos-reales", REPOSITORIO / "docs" / ".." / "x"])
def test_carpeta_dentro_del_repositorio(carpeta) -> None:
    existia = carpeta.exists()
    with pytest.raises(ValueError, match="dentro del repositorio"):
        crear_app(carpeta)
    assert carpeta.exists() == existia  # se rechaza antes de crearla


def test_repositorio_es_la_raiz() -> None:
    assert (REPOSITORIO / "CLAUDE.md").is_file() and (REPOSITORIO / "legacy").is_dir()


def test_crea_la_carpeta_si_falta(tmp_path) -> None:
    c = cliente(tmp_path / "a" / "b")
    assert importar(c, planilla_b()).status_code == 201
