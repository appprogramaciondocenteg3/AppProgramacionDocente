"""Las ventanas corregidas en la API (Sesión 13g, specs/escenario-ventanas, V-23), por HTTP y con datos inventados.

El escenario B (fixtures/escenario-b) tiene un choque: en la fotografía, el alumno 2 lleva AAA1001-02 y
CCC3003-01, las dos en Lu 3-4. En el modo antiguo ese traslape suma 7 ventanas (G-06: 11 crudas entre 9
alumnos con carga); en v23 es solo un choque: 11 − 7 = 4 crudas (specs/ventanas-corregidas: con bloques
válidos, cruda v23 = cruda antigua − 7 × choques).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from apoyo_escenario import alterar, b_antiguo, cliente, crear_b, predecir, sin_modo_ventanas
from app.escenarios.almacen import Almacen

CCC = {"paralelo": "CCC3003-01", "bloqueDesde": 1}  # el paralelo del choque, en Lu 3-4
SACA_EL_CHOQUE = {**CCC, "destino": 9}  # a Ma 5-6, donde nadie tiene clase: el choque desaparece
CON_CHOQUE = ["AAA1001", "BBB2002", "CCC3003"]  # ninguna combinación sin choque (sinChoque 0 de 4)


@pytest.fixture
def c(tmp_path):
    return cliente(tmp_path)


@pytest.fixture
def url(c):
    u = crear_b(c)
    assert predecir(c, u, 1).status_code == 200
    return u


def _ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def _error(r, estado, codigo):
    assert (r.status_code, r.json().get("codigo")) == (estado, codigo), r.text
    return r.json()["mensaje"]


def _escenario(carpeta: Path, url: str):
    return Almacen(carpeta).obtener(url.rsplit("/", 1)[1])


# --- El modo en los escenarios nuevos ---


def test_un_escenario_nuevo_cuenta_en_v23(c) -> None:
    e = _ok(c.get(crear_b(c)))
    assert e["configuracion"]["modoVentanas"] == "v23"


def test_resumen_a_mano(c, url, tmp_path, esperado) -> None:
    """El choque se ve como choque (1) y no como 7 ventanas: 4 / 9 por alumno, no las 11 / 9 de G-06."""
    r = _ok(c.get(url))["fotografia"]["resumen"]
    assert (r["choques"], r["alumnosConChoque"], r["ventanasPorAlumno"]) == (1, 1, 4 / 9)
    assert esperado("G-06")["resultado"]["resumen"]["ventanasPorAlumno"] == 11 / 9  # el modo antiguo
    e = _escenario(tmp_path, url)
    assert (e.trabajo["estado"]["totVentanaCruda"], e.trabajo["estado"]["totChoques"]) == (4, 1)


def test_la_fotografia_es_la_misma_en_los_dos_modos(c, url, tmp_path) -> None:
    """La mejora local decide igual en los dos modos (specs/ventanas-corregidas): solo cambian las cifras."""
    otra = tmp_path / "antiguo"
    otra.mkdir()
    _, u_antiguo = b_antiguo(otra)
    assert _escenario(tmp_path, url).fotografia["alumnos"] == _escenario(otra, u_antiguo).fotografia["alumnos"]


# --- Las mismas cifras por los cuatro caminos: resumen, detalle, diagnósticos y un movimiento ---


def test_detalle(c, url) -> None:
    resumen = _ok(c.get(url))["fotografia"]["resumen"]
    a = _ok(c.post(f"{url}/analisis", json={"paralelo": "CCC3003-01", "bloque": 1}))["analisis"]
    assert a["resumenFoto"] == resumen and resumen["ventanasPorAlumno"] == 4 / 9
    # Sacar CCC3003-01 de Lu 3-4 quita el choque, pero ya no 7 ventanas (en el modo antiguo, −7).
    primera = a["sugerencias"][0]
    assert (primera["hacia"], primera["deltaChoques"], primera["deltaVentanaCruda"]) == ("Ma 5 - 6", -1, 0)
    s = _ok(c.post(f"{url}/sugerencias", json=CCC))["sugerencias"][0]
    assert (s["hacia"], s["deltaVentanaCruda"]) == ("Ma 5 - 6", 0)


def test_diagnosticos_combinaciones(c, url) -> None:
    """Las tres mejores tienen el choque de Lu 1-2 (bloques 0, 0, 1 y 28): 0 ventanas, no 7."""
    r = _ok(c.get(f"{url}/diagnosticos/combinaciones", params={"asignaturas": CON_CHOQUE}))["combinaciones"]
    assert (r["sinChoque"], r["total"]) == (0, 4)
    assert r["mejores"][0] == {"paralelos": ["CCC3003-01", "AAA1001-01", "BBB2002-01"], "choques": 1, "ventanas": 0}
    assert all((m["choques"], m["ventanas"]) == (1, 0) for m in r["mejores"])


def test_diagnosticos_reparto(c, url, tmp_path) -> None:
    """Las ventanas medias de cada paralelo de AAA1001, sin los 7 de cada alumno que chocaría."""
    r = _ok(c.get(f"{url}/diagnosticos/reparto", params={"asignatura": "AAA1001"}))["reparto"]
    otra = tmp_path / "antiguo"
    otra.mkdir()
    ca, ua = b_antiguo(otra)
    antiguo = _ok(ca.get(f"{ua}/diagnosticos/reparto", params={"asignatura": "AAA1001"}))["reparto"]
    assert [(f["paralelo"], f["chocarian"], f["ventanas"]) for f in r["filas"]] == [
        ("AAA1001-01", 2, 5 / 7), ("AAA1001-02", 4, 4 / 7)]
    # Cada uno de los que chocarían llevaba 7 de más: (5 + 7·2) / 7 y (4 + 7·4) / 7.
    assert [f["ventanas"] for f in antiguo["filas"]] == [19 / 7, 32 / 7]


def test_movimiento(c, url, tmp_path) -> None:
    """Lo que estima ``/simular`` es lo que queda al mover, y lo mismo al leerlo de nuevo del archivo."""
    antes = _ok(c.get(url))
    s = _ok(c.post(f"{url}/simular", json=SACA_EL_CHOQUE))
    assert s["antes"] == antes["fotografia"]["resumen"]
    assert (s["despues"]["choques"], s["despues"]["ventanasPorAlumno"], s["deltaVentanas"]) == (0, 4 / 9, 0)
    cambio = {"tipo": "mover", **SACA_EL_CHOQUE, "salaDestino": s["salaDestino"]}
    v = _ok(c.post(f"{url}/cambios", json={"version": antes["version"], "cambio": cambio}))
    assert v["fotografia"]["resumen"] == s["despues"]
    assert _ok(cliente(tmp_path).get(url))["fotografia"]["resumen"] == s["despues"]  # sin nada en memoria


def test_movimiento_que_crea_un_choque(c, url) -> None:
    """Al revés: mover CCC3003-01 a Lu 1-2, con AAA1001-01 y BBB2002-01, crea choques sin sumar 7 por cada uno."""
    antes = _ok(c.get(url))
    s = _ok(c.post(f"{url}/simular", json={**CCC, "destino": 0, "forma": "afectados", "reubicar": False}))
    assert s["despues"]["choques"] > s["antes"]["choques"]
    e = _ok(c.post(f"{url}/sugerencias", json={**CCC, "reubicar": False}))
    sug = next(x for x in e["sugerencias"] if x["idHasta"] == 0)
    assert sug["deltaChoques"] / e["replicas"] == s["deltaChoques"]
    # La cruda total cambia lo mismo por los dos caminos: la estimación y la simulación completa.
    con_carga = 9
    assert sug["deltaVentanaCruda"] / con_carga == pytest.approx(s["deltaVentanas"])
    # Sale el choque de Lu 3-4 (alumno 2) y entran tres en Lu 1-2 (alumnos 2, 3 y 4): +2 choques y,
    # sin huecos nuevos, 0 ventanas. En el modo antiguo, +14 (7 por cada choque de más).
    assert (sug["deltaChoques"], sug["deltaVentanaCruda"], s["deltaVentanas"]) == (2, 0, 0)
    assert antes["fotografia"]["resumen"] == s["antes"]


# --- Un escenario guardado antes de esta sesión ---


def test_escenario_anterior_se_abre_en_el_modo_antiguo(tmp_path) -> None:
    c, url = b_antiguo(tmp_path)
    e = _ok(c.get(url))
    assert "modoVentanas" not in e["configuracion"]
    assert e["fotografia"]["resumen"]["ventanasPorAlumno"] == 11 / 9  # G-06
    assert _ok(c.get(f"{url}/vigencia"))["alDia"] is True
    s = _ok(c.post(f"{url}/simular", json=SACA_EL_CHOQUE))
    assert s["deltaVentanas"] == 4 / 9 - 11 / 9  # en el modo antiguo, el choque se lleva sus 7
    cambio = {"tipo": "mover", **SACA_EL_CHOQUE, "salaDestino": s["salaDestino"]}
    v = _ok(c.post(f"{url}/cambios", json={"version": e["version"], "cambio": cambio}))
    assert v["fotografia"]["resumen"] == s["despues"]


def test_cambiar_de_modo_pide_regenerar(c, url, tmp_path) -> None:
    """Si un archivo cambia de modo después de generar la fotografía, la vigencia lo nota (las huellas
    suman ``"v23"``): las consultas responden 409 en vez de mezclar los dos modos."""
    c2 = alterar(tmp_path, url, sin_modo_ventanas)
    vig = _ok(c2.get(f"{url}/vigencia"))
    assert vig["alDia"] is False
    _error(c2.post(f"{url}/simular", json=SACA_EL_CHOQUE), 409, "fotografia_desactualizada")
    v = _ok(c2.get(url))["version"]
    _ok(c2.post(f"{url}/fotografia", json={"version": v}))
    assert _ok(c2.get(f"{url}/vigencia"))["alDia"] is True


# --- La ventana ideal ---


@pytest.mark.parametrize("v", [0, -1, None, "", "4"])
def test_ventana_ideal_invalida_es_un_error_de_datos(c, url, tmp_path, v) -> None:
    """Ninguna ruta la deja editar: solo llega mal si el archivo guardado la trae así."""
    c2 = alterar(tmp_path, url, lambda d: d["configuracion"].update(ventanaIdeal=v))
    for r in (c2.get(url), c2.get(f"{url}/fotografia"),
              c2.get(f"{url}/diagnosticos/combinaciones", params={"asignaturas": CON_CHOQUE})):
        assert "ventana ideal" in _error(r, 422, "ventana_ideal_invalida")


def test_revision_ventana_ideal_invalida_al_escribir_no_cambia_el_archivo(c, url, tmp_path) -> None:
    """Revisión de la Sesión 13g: también las rutas que escriben responden el 422, y el archivo queda igual."""
    c2 = alterar(tmp_path, url, lambda d: d["configuracion"].update(ventanaIdeal=0))
    archivo = tmp_path / (url.rsplit("/", 1)[1] + ".json")
    antes = archivo.read_text(encoding="utf-8")
    for r in (predecir(c2, url, 2), c2.post(f"{url}/fotografia", json={"version": 2}),
              c2.patch(f"{url}/configuracion", json={"version": 2, "usarBusquedaLocal": False}),
              c2.post(f"{url}/simular", json=SACA_EL_CHOQUE)):
        _error(r, 422, "ventana_ideal_invalida")
    assert archivo.read_text(encoding="utf-8") == antes


def test_ventana_ideal_en_el_modo_antiguo_no_es_error(tmp_path) -> None:
    """El modo antiguo la reemplaza por 4 en las ventanas del alumno (R-MET-02 [OBS])."""
    c, url = b_antiguo(tmp_path)
    c2 = alterar(tmp_path, url, lambda d: d["configuracion"].update(ventanaIdeal=0))
    assert _ok(c2.get(url))["fotografia"]["resumen"]["ventanasPorAlumno"] == 11 / 9


def test_ventana_ideal_decimal_se_acepta(c, url, tmp_path) -> None:
    """specs/ventanas-corregidas, pregunta 1 [PROP]: 2,5 vale."""
    c2 = alterar(tmp_path, url, lambda d: d["configuracion"].update(ventanaIdeal=2.5))
    assert _ok(c2.get(url))["fotografia"]["resumen"]["choques"] == 1


def test_agregar_una_clase(c, url) -> None:
    """Otra edición que lee el modo de la configuración: una ayudantía de CCC3003-01 en Lu 1-2 choca con
    AAA1001-01 o BBB2002-01 a tres de sus cuatro alumnos (2, 3 y 4), sin huecos nuevos: 0 ventanas de más,
    no 21."""
    r = _ok(c.post(f"{url}/agregar/simular", json={"paralelo": "CCC3003-01", "actividad": "AYUDANTIA", "destino": 0}))
    # 1 + 3 choques; alumnos con choque, 1 + 2 (el alumno 2 ya tenía el de Lu 3-4).
    assert (r["despues"]["choques"], r["delta"], r["deltaVentanas"]) == (4, 2, 0)
    assert r["despues"]["ventanasPorAlumno"] == 4 / 9
