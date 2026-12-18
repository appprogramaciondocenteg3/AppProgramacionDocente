"""El escenario por HTTP (Sesión 13b, specs/escenario): importar, predecir, configurar y sus errores."""

from __future__ import annotations

import copy
import json
from types import SimpleNamespace

import pytest

from apoyo_escenario import PARAMETROS_B, alterar, cliente, crear_b, importar, leer_b, planilla_b, predecir, sin_modo_ventanas
from apoyo_importacion import MALLAS_MINIMA, PLANILLA_A, planilla_minima
from app import main
from app.escenarios import servicio
from app.escenarios.almacen import Almacen
from motor.config import config_por_defecto
from motor.prediccion import matriz_prediccion
from motor.vigencia import hash_filas


@pytest.fixture
def c(tmp_path):
    return cliente(tmp_path)


def _sin_servicio(resumen):
    r = copy.deepcopy(resumen)
    for x in r["choquesTop"]:
        assert x.pop("servicio") is False
    return r


# --- Criterio 1: G-06 y G-07 de punta a punta ---


def test_escenario_b_da_g06_y_g07(tmp_path, esperado) -> None:
    # G-06 y G-07 son del modo antiguo de las ventanas: B guardado antes de la Sesión 13g.
    url = crear_b(cliente(tmp_path))
    c = alterar(tmp_path, url, sin_modo_ventanas)
    r = predecir(c, url, 1)
    assert r.status_code == 200, r.text
    foto = r.json()["fotografia"]
    assert foto["resumen"] == _sin_servicio(esperado("G-06")["resultado"]["resumen"])
    assert (foto["replicas"], foto["busquedaLocal"], r.json()["version"]) == (1, True, 2)

    r2 = c.patch(f"{url}/configuracion", json={"version": 2, "usarBusquedaLocal": False})
    assert r2.status_code == 200 and r2.json()["configuracion"]["usarBusquedaLocal"] is False
    foto2 = r2.json()["fotografia"]
    assert foto2["resumen"] == _sin_servicio(esperado("G-07")["resultado"]["resumen"])
    assert foto2["origen"]["config"] != foto["origen"]["config"]
    assert foto2["origen"]["pred"] == foto["origen"]["pred"]
    assert c.get(f"{url}/fotografia").json()["fotografia"] == foto2

    e = Almacen(tmp_path).obtener(url.rsplit("/", 1)[1])
    estado = esperado("G-07")["resultado"]["estado"]
    assert {k: e.trabajo["estado"][k] for k in estado} == estado
    # La predicción generada es la del fixture, y su huella va sobre matriz_prediccion.
    assert matriz_prediccion(e.prediccion["asignaciones"]) == leer_b("prediccion.json")
    assert foto["origen"]["pred"] == hash_filas(leer_b("prediccion.json"))


def test_volver_a_la_mejora_local_da_lo_mismo(c) -> None:
    url = crear_b(c)
    antes = predecir(c, url, 1).json()["fotografia"]
    c.patch(f"{url}/configuracion", json={"version": 2, "usarBusquedaLocal": False})
    assert c.patch(f"{url}/configuracion", json={"version": 3, "usarBusquedaLocal": True}).json()["fotografia"] == antes


# --- Importar ---


def test_importar_crea_el_escenario(c) -> None:
    r = importar(c, PLANILLA_A.read_bytes())
    assert r.status_code == 201
    e = r.json()
    previo = c.post("/importar", files={"archivo": ("p.xlsx", PLANILLA_A.read_bytes())}).json()
    assert (e["informe"], e["resumen"], e["cargada"]) == (previo["informe"], previo["resumen"], True)
    assert e["version"] == 1 and e["fotografia"] is None and e["avisos"] == []
    assert e["configuracion"] == {"modoNormalizacion": "v09", "siglasConGuion": ["FIN100-14"],
                                  "usarBusquedaLocal": True, "reservasComoBloqueo": True, "modoVentanas": "v23"}
    cat = e["catalogo"]
    assert {"FIN100-14", "IER010"} <= set(cat["asignaturas"]) and "MAT1002-01" in cat["paralelos"]
    # Las listas del semestre filtran: ZZZ9999 y AAA1001-03 quedan fuera (README del fixture).
    # La reserva sale como excluida hasta la RC4 (B-05, V-21).
    assert {x["curso"] for x in cat["excluidas"]} == {"ZZZ9999", "AAA1001", "RESERVADO DECANA"}
    columnas = {s["columna"] for s in e["salas"]}
    assert all(x["columna"] + 1 in columnas for x in cat["entradas"])
    assert c.get(f"/escenarios/{e['escenarioId']}").json() == e


def test_la_celda_invalida_importada_queda_vacia_y_avisada(c) -> None:
    """E5 (equipo, 2026-12-15): no ocupa la sala ni llega al catálogo; el informe dice dónde estaba."""
    e = importar(c, PLANILLA_A.read_bytes()).json()
    assert e["catalogo"]["invalidas"] == []
    assert not [x for x in e["catalogo"]["entradas"] if (x["fila"], x["columna"]) == (3, 3)]
    (aviso,) = [a for a in e["informe"]["avisos"]
                if (a["hoja"], a["codigo"]) == ("HorariosYSalas", "paralelo_invalido")]
    assert (aviso["celda"], aviso["texto"]) == ("D4", "FIN100-1401")


def test_planilla_a_llega_a_la_fotografia(c) -> None:
    url = "/escenarios/" + importar(c, PLANILLA_A.read_bytes()).json()["escenarioId"]
    r = c.post(f"{url}/prediccion", json={"version": 1})  # con los parámetros por defecto
    assert r.status_code == 200, r.text
    assert r.json()["fotografia"]["replicas"] == r.json()["parametros"]["N_SIMULACIONES"] == 20
    assert r.json()["fotografia"]["resumen"]["alumnos"] > 0


def test_no_salen_datos_de_alumnos(c) -> None:
    url = crear_b(c)
    for r in (predecir(c, url, 1), c.get(url), c.get(f"{url}/prediccion"), c.get(f"{url}/fotografia")):
        assert r.status_code == 200
        assert "asignaciones" not in r.text and "AAA1001, BBB2002" not in r.text and '"datos"' not in r.text


@pytest.mark.parametrize("contenido,codigo", [(planilla_minima(MALLAS=None), "hoja_faltante"),
                                              (b"no es un xlsx", "archivo_ilegible")])
def test_importar_con_error_no_crea_nada(c, tmp_path, contenido, codigo) -> None:
    r = importar(c, contenido)
    assert r.status_code == 422
    assert r.json()["cargada"] is False and r.json()["informe"]["errores"][0]["codigo"] == codigo
    assert list(tmp_path.iterdir()) == []


def test_importar_muy_grande_da_413(c, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(main, "LIMITE_BYTES", 100)
    assert importar(c, planilla_b()).status_code == 413
    assert list(tmp_path.iterdir()) == []


def test_siglas_con_guion_van_a_la_configuracion(c) -> None:
    e = importar(c, planilla_b(), siglas_con_guion="FIN100-14, ABC10-2").json()
    assert e["configuracion"]["siglasConGuion"] == ["FIN100-14", "ABC10-2"]
    vacia = importar(c, planilla_b(), siglas_con_guion=" , ").json()  # R5: la de por defecto
    assert vacia["configuracion"]["siglasConGuion"] == ["FIN100-14"]


# --- Predicción ---


def test_parametros_por_defecto_y_guardados(c) -> None:
    url = crear_b(c)
    antes = c.get(f"{url}/prediccion").json()
    assert antes["prediccion"] is None and antes["parametros"]["N_SIMULACIONES"] == 20
    assert predecir(c, url, 1, N_SIMULACIONES="2", RUIDO_PROB="0,05").status_code == 200
    d = c.get(f"{url}/prediccion").json()
    assert d["parametros"]["N_SIMULACIONES"] == 2 and d["parametros"]["RUIDO_PROB"] == 0.05
    assert d["prediccion"]["replicas"] == 2 and d["prediccion"]["alumnosSimulados"] == 18  # R sale de la predicción
    r = c.post(f"{url}/prediccion", json={"version": 2})  # sin parámetros: los guardados
    assert r.json()["parametros"] == d["parametros"] and r.json()["fotografia"]["replicas"] == 2


def test_texto_sin_el_recordatorio_y_con_los_segundos(c, monkeypatch) -> None:
    url = crear_b(c)
    tiempos = iter([100.0, 103.6])
    monkeypatch.setattr(servicio, "time", SimpleNamespace(perf_counter=lambda: next(tiempos)))
    texto = predecir(c, url, 1).json()["prediccion"]["texto"]
    assert texto.startswith("Predicción lista en 4 s (semilla 12345).\n\n9 alumnos × 1 réplicas = 9 filas.")
    assert texto.endswith("ninguno con el horario actual.")
    assert "Recuerda" not in texto


@pytest.mark.parametrize("cambio,mensaje", [
    ({"N_SIMULACIONES": 0}, "Réplicas: debe ser un entero entre 1 y 200."),
    ({"N_SIMULACIONES": [5]}, "Réplicas: debe ser un entero entre 1 y 200."),  # las listas se rechazan
    ({"SEMILLA": "abc"}, "Semilla: debe ser un entero entre 0 y 2147483647."),
])
def test_parametros_invalidos_no_cambian_nada(c, cambio, mensaje) -> None:
    url = crear_b(c)
    predecir(c, url, 1)
    antes = c.get(url).json(), c.get(f"{url}/prediccion").json()
    r = predecir(c, url, 2, **cambio)
    assert r.status_code == 422 and r.json() == {"codigo": "parametros_invalidos", "mensaje": mensaje}
    assert (c.get(url).json(), c.get(f"{url}/prediccion").json()) == antes


def test_parametros_incompletos(c) -> None:
    r = c.post(f"{crear_b(c)}/prediccion", json={"version": 1, "parametros": {"N_SIMULACIONES": 1}})
    assert r.status_code == 422 and r.json()["codigo"] == "parametros_invalidos"


@pytest.mark.parametrize("falta", list(PARAMETROS_B))
def test_falta_cualquier_parametro(c, falta) -> None:
    """Revisión, H1: sin ``PERIODO_IMPAR`` se simulaba el otro semestre sin avisar."""
    url = crear_b(c)
    parametros = {k: v for k, v in PARAMETROS_B.items() if k != falta}
    r = c.post(f"{url}/prediccion", json={"version": 1, "parametros": parametros})
    assert r.status_code == 422 and r.json() == {"codigo": "parametros_invalidos", "mensaje": f"Faltan parámetros: {falta}."}
    assert c.get(url).json()["version"] == 1


def test_parametro_desconocido(c) -> None:
    """Revisión, H1: un nombre mal escrito no se ignora."""
    url = crear_b(c)
    r = predecir(c, url, 1, PERIODO_INPAR=True)
    assert r.status_code == 422
    assert r.json() == {"codigo": "parametros_invalidos", "mensaje": "Parámetros desconocidos: PERIODO_INPAR."}
    cuerpo = json.dumps({"version": 1, "parametros": {**PARAMETROS_B, "\ud800": 1}})  # no cabe en UTF-8
    r = c.post(f"{url}/prediccion", content=cuerpo, headers={"content-type": "application/json"})
    assert r.status_code == 422 and r.json()["codigo"] == "parametros_invalidos"


def test_los_parametros_que_entrega_la_api_se_aceptan(c) -> None:
    url = crear_b(c)
    parametros = c.get(f"{url}/prediccion").json()["parametros"]
    assert c.post(f"{url}/prediccion", json={"version": 1, "parametros": parametros}).status_code == 200


def test_sin_alumnos_simulados_conserva_la_prediccion(c) -> None:
    solo_encabezado = [["carrera", "codigo", "claves_cursando", "claves_no_aprobadas", "opt_faltantes"]]
    url = "/escenarios/" + importar(c, planilla_b(ALUMNOS=solo_encabezado)).json()["escenarioId"]
    con_ingresos = {"INGRESOS": {"ICI": 3, "ICD": 0, "INF": 0}}
    assert predecir(c, url, 1, **con_ingresos).status_code == 200
    antes = c.get(url).json(), c.get(f"{url}/prediccion").json()
    r = predecir(c, url, 2)
    assert r.status_code == 422 and r.json()["codigo"] == "prediccion_imposible"
    assert r.json()["mensaje"].startswith("La predicción no tiene filas")
    assert (c.get(url).json(), c.get(f"{url}/prediccion").json()) == antes


# --- Avisos (V-03) ---


def test_sigla_invalida_en_mallas_da_un_aviso(c) -> None:
    mallas = [MALLAS_MINIMA[0], ["AAA1001", 4, "", 1, "", "SI", "", "ICI", 1], ["FIN100-1401", 4, "", 2, "", "SI", "", "ICI", 1]]
    alumnos = [["carrera", "codigo", "claves_cursando", "claves_no_aprobadas", "opt_faltantes"],
               *[["INGENIERÍA CIVIL INFORMÁTICA", "101-2", "", "AAA1001, FIN100-1401", 0]] * 3]
    url = "/escenarios/" + importar(c, planilla_b(MALLAS=mallas, ALUMNOS=alumnos)).json()["escenarioId"]
    avisos = predecir(c, url, 1).json()["avisos"]
    assert [(a["nivel"], a["codigo"], a["hoja"], a["texto"]) for a in avisos] == [
        ("advertencia", "sigla_invalida", "MALLAS", "FIN100-1401")]
    assert "La piden 3 alumnos simulados" in avisos[0]["mensaje"]
    assert c.get(url).json()["avisos"] == avisos


def test_celda_invalida_da_un_aviso_con_su_celda(c, tmp_path) -> None:
    """La importación ya vacía esas celdas: aquí se pone una a mano, como podría dejarla una edición."""
    e = Almacen(tmp_path).obtener(crear_b(c).rsplit("/", 1)[1])
    e.datos["horarios"][4][3] = "FIN100-1401"
    (aviso,) = servicio.avisos(e)
    assert (aviso["codigo"], aviso["hoja"], aviso["celda"], aviso["texto"]) == (
        "paralelo_invalido", "HorariosYSalas", "D5", "FIN100-1401")


# --- Versión, candado y otros errores ---


def test_version_desactualizada(c) -> None:
    url = crear_b(c)
    predecir(c, url, 1)
    antes = c.get(url).json()
    for r in (predecir(c, url, 1), c.patch(f"{url}/configuracion", json={"version": 1, "usarBusquedaLocal": False})):
        assert r.status_code == 409
        assert (r.json()["codigo"], r.json()["version"]) == ("version_desactualizada", 2)
    assert c.get(url).json() == antes


def test_un_cambio_a_la_vez(c, monkeypatch) -> None:
    """Un segundo cambio durante una predicción recibe 409; leer no espera."""
    url = crear_b(c)
    original, durante = servicio.generar_prediccion, []

    def lenta(*args, **kw):
        durante.append(c.patch(f"{url}/configuracion", json={"version": 1, "usarBusquedaLocal": False}))
        durante.append(c.get(url))
        return original(*args, **kw)

    monkeypatch.setattr(servicio, "generar_prediccion", lenta)
    assert predecir(c, url, 1).status_code == 200
    assert durante[0].status_code == 409 and durante[0].json()["codigo"] == "escenario_ocupado"
    assert durante[1].status_code == 200 and durante[1].json()["version"] == 1
    monkeypatch.undo()
    assert predecir(c, url, 2).status_code == 200  # el candado quedó libre


def test_el_candado_se_libera_tras_un_error(c) -> None:
    url = crear_b(c)
    assert predecir(c, url, 1, N_SIMULACIONES=0).status_code == 422
    assert predecir(c, url, 1).status_code == 200


def test_configurar_sin_prediccion_y_con_el_mismo_valor(c) -> None:
    url = crear_b(c)
    r = c.patch(f"{url}/configuracion", json={"version": 1, "usarBusquedaLocal": True})
    assert (r.status_code, r.json()["version"]) == (200, 1)  # nada que guardar
    r = c.patch(f"{url}/configuracion", json={"version": 1, "usarBusquedaLocal": False})
    assert (r.json()["version"], r.json()["fotografia"]) == (2, None)
    assert predecir(c, url, 2).json()["fotografia"]["busquedaLocal"] is False


@pytest.mark.parametrize("cuerpo", [{"usarBusquedaLocal": False}, {"version": 1, "usarBusquedaLocal": "no"},
                                    {"version": 1, "usarBusquedaLocal": False, "siglasConGuion": []}])
def test_configuracion_mal_formada(c, cuerpo) -> None:
    """Sin versión, con otro tipo o con algo que no se edita: no se ignora en silencio."""
    assert c.patch(f"{crear_b(c)}/configuracion", json=cuerpo).status_code == 422


@pytest.mark.parametrize("ruta,metodo,cuerpo", [
    ("prediccion", "POST", b'{"version": NaN}'), ("prediccion", "POST", b'{"version": Infinity}'),
    ("prediccion", "POST", b'{"version": 1e400}'), ("prediccion", "POST", b'{"version": 1, "x": NaN}'),
    ("prediccion", "POST", b'{"version": 1, "x": "\\ud800"}'), ("prediccion", "POST", b'{"version": 1, "\\ud800": 1}'),
    ("configuracion", "PATCH", b'{"version": 1, "usarBusquedaLocal": NaN}')])
def test_cuerpo_que_no_se_puede_repetir_en_json(c, ruta, metodo, cuerpo) -> None:
    """Revisión, H2: FastAPI repetía el valor en su 422 y, si no cabe en JSON, respondía 500."""
    r = c.request(metodo, f"{crear_b(c)}/{ruta}", content=cuerpo, headers={"content-type": "application/json"})
    assert r.status_code == 422
    (error,) = r.json()["detail"]
    assert error["loc"][0] == "body" and error["msg"] and "input" not in error


@pytest.mark.parametrize("id_malo", ["0" * 32, "abc", "..%2F..%2Fsecreto", "A" * 32, "0" * 32 + "%0A"])
def test_id_que_no_existe_o_no_es_un_id(c, tmp_path, id_malo) -> None:
    (tmp_path.parent / "secreto.json").write_text("{}", encoding="utf-8")
    r = c.get(f"/escenarios/{id_malo}")
    assert r.status_code == 404
    assert c.post(f"/escenarios/{id_malo}/prediccion", json={"version": 1}).status_code == 404


def test_sin_carpeta_da_503_y_lo_demas_funciona() -> None:
    sin = cliente(None)
    for r in (importar(sin, planilla_b()), sin.get("/escenarios/" + "0" * 32)):
        assert r.status_code == 503 and "ESCENARIOS_DIR" in r.json()["mensaje"]
    assert sin.get("/salud").status_code == 200
    assert sin.post("/importar", files={"archivo": ("p.xlsx", planilla_b())}).status_code == 200


def test_la_configuracion_por_defecto_no_se_toca(c) -> None:
    antes = config_por_defecto()
    predecir(c, crear_b(c), 1)
    assert config_por_defecto() == antes and PARAMETROS_B["INGRESOS"]["ICI"] == 0
