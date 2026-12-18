"""Las consultas del escenario por HTTP (Sesión 13b2, specs/escenario-consultas): campos de la
interfaz, sugerencias, análisis, simulación, salas libres, choques y vigencia."""

from __future__ import annotations

import copy
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from apoyo_escenario import alterar, b_antiguo, cliente, crear_b, importar, leer_b, planilla_b, predecir
from apoyo_importacion import PLANILLA_A
from app.escenarios import consultas, instalar
from app.escenarios.almacen import Almacen
from app.escenarios.vistas import numero_real, resumen_visible
from app.main import _importar
from motor.catalogo import Normalizacion

CCC = {"paralelo": "CCC3003-01", "bloqueDesde": 1}


@pytest.fixture
def c(tmp_path):
    return cliente(tmp_path)


@pytest.fixture
def url(c):
    u = crear_b(c)
    assert predecir(c, u, 1).status_code == 200
    return u


@pytest.fixture
def url_a(c):
    u = "/escenarios/" + importar(c, PLANILLA_A.read_bytes()).json()["escenarioId"]
    assert c.post(f"{u}/prediccion", json={"version": 1}).status_code == 200
    return u


def _ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def _error(r, estado, codigo):
    assert (r.status_code, r.json().get("codigo")) == (estado, codigo), r.text
    return r.json()["mensaje"]


def _entrada(e, fila, columna):
    return next(x for x in e["catalogo"]["entradas"] if (x["fila"], x["columna"]) == (fila, columna))


# --- Campos nuevos de GET /escenarios/{id} (pedidos de la 16b y 16c) ---


def test_campos_de_la_interfaz_en_la_planilla_a(c, url_a) -> None:
    e = _ok(c.get(url_a))
    asignaturas = {x["asignatura"]: x for x in e["asignaturas"]}
    assert list(asignaturas) == sorted(asignaturas)
    assert asignaturas["AAA1001"] == {"asignatura": "AAA1001", "nombre": "Álgebra Inventada", "semestre": "1",
                                      "carreras": ["ICI", "INF"], "tipo": "NORMAL"}
    assert "OTR7007" in asignaturas and "OTR7007" not in e["catalogo"]["asignaturas"]  # de la lista, sin clases
    assert "ZZZ9999" not in asignaturas
    assert {k: e["profesores"][0][k] for k in ("sigla", "nombre")} == {"sigla": "A", "nombre": "ANA PEREZ"}
    assert len(e["profesores"]) == 5
    assert e["bloquesProtegidos"] == [24]

    real, replica = _entrada(e, 2, 3), _entrada(e, 2, 8)
    assert (real["replica"], real["columnaReal"], real["profesores"]) == (False, None, ["ANA PEREZ"])
    assert (replica["replica"], replica["columnaReal"], replica["profesores"]) == (True, 3, [])
    assert _entrada(e, 2, 18)["texto"] == "MAT1002-X" and _entrada(e, 2, 18)["paralelo"] == "MAT1002-01"
    ayudantias = [x for x in e["catalogo"]["entradas"] if x["actividad"] == "AYUDANTIA"]
    assert ayudantias and all(x["profesores"] == [] for x in ayudantias)


def test_los_campos_anteriores_no_cambian(c, url_a, tmp_path) -> None:
    """``entradas`` y ``salas`` solo suman claves; ``excluidas`` conserva las reservas (RC4)."""
    e = _ok(c.get(url_a))
    guardado = Almacen(tmp_path).obtener(url_a.rsplit("/", 1)[1])
    nuevos = ("texto", "pideA3", "salaVisible", "columnaReal", "profesores", "est")  # est: Sesión 13e
    assert [{k: v for k, v in x.items() if k not in nuevos} for x in e["catalogo"]["entradas"]] == \
        guardado.catalogo["entradas"]
    de_salas = ("nombreVisible", "genesis", "replicaDe")  # genesis y replicaDe: Sesión 13e
    assert [{k: v for k, v in s.items() if k not in de_salas} for s in e["salas"]] == guardado.datos["salas"]
    assert any(x["texto"].startswith("RESERV") for x in e["catalogo"]["excluidas"])


def test_salas_repetidas_y_a3(c) -> None:
    h = leer_b("horario.json")
    h[0][3] = h[0][8] = "PISCIS"
    h[2][6] = "A3*"  # AAA1001-1 pide la A3
    e = importar(c, planilla_b(HorariosYSalas=h)).json()
    assert [s["nombreVisible"] for s in e["salas"]] == ["PISCIS 1", "PISCIS 2", "S3"]
    assert [s["nombre"] for s in e["salas"]] == ["PISCIS", "PISCIS", "S3"]
    a3, otra = _entrada(e, 2, 3), _entrada(e, 2, 8)
    assert (a3["pideA3"], a3["salaVisible"], a3["sala"]) == (True, "A3★", "A3*")  # sala: la celda, como antes
    assert (otra["pideA3"], otra["salaVisible"]) == (False, "PISCIS 2")


def test_sala_con_nombre_de_js_se_puede_leer(c) -> None:
    h = leer_b("horario.json")
    h[0][3] = "constructor"
    r = importar(c, planilla_b(HorariosYSalas=h))
    assert r.status_code == 201 and r.json()["salas"][0]["nombreVisible"] == "constructor"
    url = "/escenarios/" + r.json()["escenarioId"]
    assert "constructor" in _error(c.get(f"{url}/diagnosticos"), 422, "dato_no_admitido")
    predecir(c, url, 1)
    assert _ok(c.post(f"{url}/simular", json={**CCC, "destino": 14}))["delta"] == -1


@pytest.mark.parametrize("paralelo,numero", [
    ("IER010-100", "100"), ("FIN100-14-06", "6"), ("AAA1001-01", "1"), ("AAA1001-10", "10"), ("MAT1000-XX", "XX")])
def test_numero_real(paralelo, numero) -> None:
    norm = Normalizacion("v09", ("FIN100-14",))
    assert numero_real(paralelo, norm) == numero
    antes = {"peores": [{"curso": "X", "paralelos": [{"paralelo": paralelo, "numero": "0", "alumnos": 1}]}],
             "choquesTop": [{"a": "x", "servicio": False}]}
    copia = copy.deepcopy(antes)
    r = resumen_visible(antes, norm)
    assert r["peores"][0]["paralelos"] == [{"paralelo": paralelo, "numero": numero, "alumnos": 1}]
    assert r["choquesTop"] == [{"a": "x"}] and antes == copia


def test_numero_real_en_todas_las_respuestas(c) -> None:
    """IER010-100 en el resumen, el reparto, su frase, el análisis y la simulación."""
    h = leer_b("horario.json")
    for fila in h:
        for k, v in enumerate(fila):
            if v == "AAA1001-2":
                fila[k] = "AAA1001-100"
    u = "/escenarios/" + importar(c, planilla_b(HorariosYSalas=h)).json()["escenarioId"]
    foto = _ok(predecir(c, u, 1))["fotografia"]

    def numeros(resumen):
        return [p["numero"] for x in resumen["peores"] if x["curso"] == "AAA1001" for p in x["paralelos"]]

    assert sorted(numeros(foto["resumen"])) == ["1", "100"]
    r = _ok(c.get(f"{u}/diagnosticos/reparto", params={"asignatura": "AAA1001"}))
    assert sorted(f["numero"] for f in r["reparto"]["filas"]) == ["1", "100"]
    assert set(r["diagnosticos"]) == {"AAA1001-01", "AAA1001-100"}
    a = _ok(c.post(f"{u}/analisis", json={"paralelo": "AAA1001-100"}))["analisis"]
    assert sorted(numeros(a["resumenFoto"])) == ["1", "100"] and a["reparto"] == r["reparto"]
    assert a["diagnosticoReparto"] == r["diagnosticos"]["AAA1001-100"]
    s = _ok(c.post(f"{u}/simular", json={**CCC, "destino": 14}))
    assert sorted(numeros(s["antes"])) == sorted(numeros(s["despues"])) == ["1", "100"]


# --- Sugerencias (G-09 y G-10) ---


@pytest.mark.parametrize("caso,reubicar", [("G-09", False), ("G-10", True)])
def test_sugerencias_del_escenario_b(tmp_path, esperado, caso, reubicar) -> None:
    c, url = b_antiguo(tmp_path)  # G-09 y G-10 son del modo antiguo de las ventanas (Sesión 13g)
    r = _ok(c.post(f"{url}/sugerencias", json={**CCC, "reubicar": reubicar}))
    resultado = esperado(caso)["resultado"]
    assert [{k: s[k] for k in resultado[0]} for s in r["sugerencias"][:5]] == resultado
    assert (r["replicas"], r["externo"], r["version"]) == (1, False, 2)
    assert len(r["sugerencias"]) == 33  # los 35 bloques menos los dos del paralelo
    assert all(s["bloqueado"] is False or s["motivo"] for s in r["sugerencias"])


def test_sugerencias_reubican_por_defecto(c, url) -> None:
    assert _ok(c.post(f"{url}/sugerencias", json=CCC)) == _ok(c.post(f"{url}/sugerencias", json={**CCC, "reubicar": True}))


def test_un_curso_de_servicio_no_tiene_sugerencias(c, url) -> None:
    r = _ok(c.post(f"{url}/sugerencias", json={"paralelo": "MAT1000-XX", "bloqueDesde": 7}))
    assert (r["externo"], r["sugerencias"]) == (True, [])


def test_profesor_supuesto(c) -> None:
    """Sin profesor no hay conflictos; con uno supuesto, los suyos (en cualquier caja)."""
    h = leer_b("horario.json")
    h[3][15] = h[30][15] = ""
    u = "/escenarios/" + importar(c, planilla_b(HorariosYSalas=h)).json()["escenarioId"]
    predecir(c, u, 1)

    def conflictos(**extra):
        r = _ok(c.post(f"{u}/sugerencias", json={**CCC, **extra}))
        return {s["idHasta"]: s["conflictos"] for s in r["sugerencias"]}

    assert conflictos()[7] == []
    assert conflictos(profesorSupuesto=" eva ")[7] == ["EVA no está disponible en ese bloque"]
    a = _ok(c.post(f"{u}/analisis", json={"paralelo": "CCC3003-01", "profesorSupuesto": "eva"}))["analisis"]
    assert (a["sinProfesor"], a["profesorSupuesto"], a["profesores"]) == (True, "EVA", ["EVA"])


# --- Análisis ---


def test_analisis_del_escenario_b(tmp_path, esperado) -> None:
    c, url = b_antiguo(tmp_path)  # G-09, en el modo antiguo de las ventanas (Sesión 13g)
    r = _ok(c.post(f"{url}/analisis", json={"paralelo": "CCC3003-01", "fila": 3, "columna": 13, "reubicar": False}))
    a = r["analisis"]
    assert a["origen"] == {"fila": 3, "columna": 13, "sala": "S3", "actividad": "CATEDRA"}
    assert (a["idBloque"], a["inscritos"], a["alumnosConChoque"]) == (1, 4, 1)
    assert a["sugerencias"][:5] == esperado("G-09")["resultado"] and len(a["sugerencias"]) == 8
    assert a["resumenFoto"] == _ok(c.get(f"{url}/fotografia"))["fotografia"]["resumen"]


@pytest.mark.parametrize("pedido,bloque", [({}, 1), ({"bloque": 28}, 28), ({"bloque": "28"}, 28),
                                           ({"fila": 30, "columna": 13}, 28), ({"fila": 5, "columna": 5}, 1),
                                           ({"fila": 999999, "columna": 999999, "bloque": 28}, 28)])
def test_analisis_ubica_la_clase(c, url, pedido, bloque) -> None:
    """La celda si aún está ahí; si no, el bloque; si no, la primera (pfUbicarParalelo_)."""
    assert _ok(c.post(f"{url}/analisis", json={"paralelo": "CCC3003-01", **pedido}))["analisis"]["idBloque"] == bloque


# --- Simular (G-11) ---


@pytest.mark.parametrize("mejora,clave", [(True, "conMejoraLocal"), (False, "sinMejoraLocal")])
def test_simular_del_escenario_b(tmp_path, esperado, mejora, clave) -> None:
    c, url = b_antiguo(tmp_path)  # G-11, en el modo antiguo de las ventanas (Sesión 13g)
    if not mejora:
        c.patch(f"{url}/configuracion", json={"version": 2, "usarBusquedaLocal": False})
    r = _ok(c.post(f"{url}/simular", json={**CCC, "destino": 14, "salaDestino": 14}))
    g = esperado("G-11")["resultado"][clave]
    cifras = {k: v for k, v in g["despues"].items() if k in r["despues"]}
    assert {"alumnosConChoque", "choques", "ventanasPorAlumno", "desbalance"} <= set(cifras)
    assert {k: r["despues"][k] for k in cifras} == cifras
    assert (r["delta"], r["deltaVentanas"], r["deltaDesbalance"]) == tuple(
        g["delta"][k] for k in ("alumnosConChoque", "ventanasPorAlumno", "desbalance"))
    assert (r["forma"], r["reubicados"], r["salaDestino"]) == ("repartir", None, 14)
    assert r["antes"] == _ok(c.get(f"{url}/fotografia"))["fotografia"]["resumen"] and r["segundos"] >= 0


@pytest.mark.parametrize("reubicar", [True, False])
def test_simular_solo_a_los_afectados_da_lo_de_la_sugerencia(c, url, reubicar) -> None:
    s = next(x for x in _ok(c.post(f"{url}/sugerencias", json={**CCC, "reubicar": reubicar}))["sugerencias"]
             if x["idHasta"] == 2)
    r = _ok(c.post(f"{url}/simular", json={**CCC, "destino": 2, "forma": "afectados", "reubicar": reubicar}))
    assert (r["delta"], r["reubicados"]) == (s["deltaAlumnosConChoque"], s["reubicados"])
    assert r["despues"]["choques"] - r["antes"]["choques"] == s["deltaChoques"]
    assert r["antes"] == _ok(c.get(f"{url}/fotografia"))["fotografia"]["resumen"]


def test_simular_desde_la_replica_mueve_la_clase_real(c, url_a) -> None:
    pedido = {"paralelo": "AAA1001-01", "bloqueDesde": 0, "destino": 16}
    real = _ok(c.post(f"{url_a}/simular", json={**pedido, "columna": 3}))
    replica = _ok(c.post(f"{url_a}/simular", json={**pedido, "columna": 8}))
    assert {**real, "segundos": 0} == {**replica, "segundos": 0}


@pytest.mark.parametrize("pedido,codigo,texto", [
    ({"paralelo": "NO0000-01"}, "paralelo_desconocido", "NO0000-01"),
    ({"paralelo": "constructor"}, "paralelo_desconocido", "constructor"),
    ({"bloqueDesde": 5}, "sin_clase_en_bloque", "Lu 11 - 12"),
    ({"columna": 3}, "sin_clase_en_bloque", "esa sala"),
    ({"destino": 28}, "movimiento_invalido", "ya tiene clases en Vi 1 - 2"),
    ({"destino": 0, "salaDestino": 4}, "movimiento_invalido", "se ocupó"),
    ({"salaDestino": 5}, "movimiento_invalido", "no es válida")])
def test_simular_con_errores(c, url, pedido, codigo, texto) -> None:
    r = c.post(f"{url}/simular", json={**CCC, "destino": 14, **pedido})
    assert texto in _error(r, 422, codigo)


def test_simular_sin_sala_libre_y_sin_la_fila_del_bloque(c, url, tmp_path) -> None:
    def llenar(d):
        fila = d["importacion"]["datos"]["horarios"][16]  # Mi 1 - 2, donde está AAA1001-1
        fila[8], fila[13] = "RESERVADO", "RESERVADO"

    otra = alterar(tmp_path, url, llenar)
    _error(otra.post(f"{url}/simular", json={**CCC, "destino": 14}), 422, "sin_sala_libre")

    def sin_bloque(d):
        d["importacion"]["datos"]["horarios"][5][0] = ""  # Lu 7 - 8, sin clases

    otra = alterar(tmp_path, url, sin_bloque)
    assert "bloque de destino" in _error(otra.post(f"{url}/simular", json={**CCC, "destino": 3}), 422,
                                         "movimiento_invalido")
    _error(otra.get(f"{url}/salas-libres", params={"bloque": 3}), 422, "movimiento_invalido")


# --- Salas libres (G-12) ---


def test_salas_libres_del_escenario_b(c, url, esperado) -> None:
    r = _ok(c.get(f"{url}/salas-libres", params={"bloque": 24, "estudiantes": 25}))
    assert (r["bloque"], r["salas"]) == (24, esperado("G-12")["resultado"]["salasLibres"])
    misma = _ok(c.get(f"{url}/salas-libres", params={"bloque": 24, "estudiantes": 25, "columna": 13}))["salas"]
    assert (misma[0]["nombre"], misma[0]["misma"], misma[0]["cabe"]) == ("S3", True, False)


# --- Choques por bloque ---


def test_choques_por_bloque(c, url, tmp_path) -> None:
    todos = _ok(c.post(f"{url}/choques", json={}))
    assert todos["bloques"] == [{"bloque": 1, "alumnosConChoque": 1, "malla": []}] and todos["replicas"] == 1
    una = [{"fila": 3, "columna": 13}]
    assert _ok(c.post(f"{url}/choques", json={"clases": una + una}))["bloques"] == []
    assert _ok(c.post(f"{url}/choques", json={"clases": []}))["bloques"] == []
    _error(c.post(f"{url}/choques", json={"clases": [{"fila": 2, "columna": 4}]}), 422, "clase_desconocida")

    def malla(d):
        listas = d["importacion"]["datos"]["listas"]
        listas["semestres"] = {"AAA1001": "1", "BBB2002": "1"}
        listas["carreras"] = {"AAA1001": ["ICI"], "BBB2002": ["ICI"]}

    otra = alterar(tmp_path, url, malla)
    pares = [{"fila": 2, "columna": 8}, {"fila": 2, "columna": 3}]
    (b,) = _ok(otra.post(f"{url}/choques", json={"clases": pares}))["bloques"]
    assert (b["bloque"], b["alumnosConChoque"]) == (0, 0)
    assert b["malla"] == [{"a": "AAA1001-01", "b": "BBB2002-01", "semestre": "1", "carreras": ["ICI"],
                           "sinAlternativa": False}]
    assert _ok(otra.post(f"{url}/choques", json={"clases": pares[::-1]}))["bloques"] == [b]


def test_la_replica_no_cuenta_como_otra_clase(c, url_a) -> None:
    clases = [{"fila": 2, "columna": 3}, {"fila": 2, "columna": 8}]
    assert _ok(c.post(f"{url_a}/choques", json={"clases": clases}))["bloques"] == []


# --- Vigencia: un caso por motivo ---


def _cambiar_prediccion(d):
    d["prediccion"]["asignaciones"][0][1] = "CCC3003"


def _agregar_paralelo(d):
    d["importacion"]["datos"]["horarios"][5][3] = "CCC3003-2"


def _cambiar_configuracion(d):
    d["configuracion"]["usarBusquedaLocal"] = False


def _sin_origen(d):
    d["fotografia"]["origen"] = {}


@pytest.mark.parametrize("cambio,motivo", [
    (_cambiar_prediccion, "cambió PREDICCION"),
    (_agregar_paralelo, "se agregaron o quitaron paralelos"),
    (_cambiar_configuracion, "cambió la configuración de la simulación"),
    (_sin_origen, "la fotografía es de una versión anterior del panel y no registra su origen")])
def test_vigencia_por_motivo(c, url, tmp_path, cambio, motivo) -> None:
    assert _ok(c.get(f"{url}/vigencia"))["alDia"] is True
    otra = alterar(tmp_path, url, cambio)
    v = _ok(otra.get(f"{url}/vigencia"))
    assert (v["alDia"], v["motivo"]) == (False, motivo) and v["marca"]
    for r in (otra.post(f"{url}/sugerencias", json=CCC), otra.post(f"{url}/simular", json={**CCC, "destino": 14}),
              otra.post(f"{url}/analisis", json={"paralelo": "CCC3003-01"}),
              otra.get(f"{url}/diagnosticos/reparto", params={"asignatura": "AAA1001"})):
        assert motivo in _error(r, 409, "fotografia_desactualizada")
    assert _ok(otra.get(f"{url}/diagnosticos"))["replicas"] == 1
    assert _ok(otra.post(f"{url}/choques", json={}))["replicas"] is None  # no cuenta con una fotografía vieja


def test_vigencia_sin_prediccion(c) -> None:
    u = crear_b(c)
    v = _ok(c.get(f"{u}/vigencia"))
    assert v == {"escenarioId": u.rsplit("/", 1)[1], "version": 1, "alDia": False, "marca": None,
                 "motivo": "todavía no hay fotografía del semestre", "cambiosDesdeFoto": None}
    for r in (c.post(f"{u}/sugerencias", json=CCC), c.post(f"{u}/simular", json={**CCC, "destino": 14}),
              c.post(f"{u}/analisis", json={"paralelo": "CCC3003-01"}),
              c.get(f"{u}/diagnosticos/reparto", params={"asignatura": "AAA1001"})):
        _error(r, 409, "sin_fotografia")
    assert _ok(c.post(f"{u}/choques", json={})) == {"escenarioId": v["escenarioId"], "version": 1, "replicas": None,
                                                    "bloques": []}
    assert _ok(c.get(f"{u}/salas-libres", params={"bloque": 24}))["salas"]


def test_vigencia_marca_y_bloques_movidos(c, url, tmp_path) -> None:
    """Mover una clase no pide regenerar (R-VIG-02). Un archivo anterior, sin fecha, usa la del escenario."""
    def mover(d):
        h = d["importacion"]["datos"]["horarios"]
        h[5][13:16], h[3][13:16] = h[3][13:16], ["", "", ""]
        del d["fotografia"]["generada"]
        d["actualizado"] = "2026-12-01T00:00:00+00:00"

    v = _ok(alterar(tmp_path, url, mover).get(f"{url}/vigencia"))
    assert (v["alDia"], v["cambiosDesdeFoto"], v["marca"]) == (True, 1, "2026-12-01T00:00:00+00:00")


def test_predecir_de_nuevo_la_pone_al_dia(c, url, tmp_path) -> None:
    otra = alterar(tmp_path, url, _agregar_paralelo)
    assert predecir(otra, url, 2).status_code == 200
    assert _ok(otra.get(f"{url}/vigencia"))["alDia"] is True


# --- Ids de bloque y cuerpos mal formados ---


@pytest.mark.parametrize("malo", [-1, 35, 1.5, True, "lunes", None, 10**400])
def test_un_id_de_bloque_invalido_no_llega_al_motor(c, url, monkeypatch, malo) -> None:
    def no(*_, **__):
        raise AssertionError("se llamó al motor")

    for f in ("sugerencias", "simular", "analizar", "libres"):
        monkeypatch.setattr(consultas, f, no)
    pedidos = [("sugerencias", {**CCC, "bloqueDesde": malo}), ("simular", {**CCC, "destino": malo}),
               ("simular", {**CCC, "bloqueDesde": malo, "destino": 3})]
    if malo is not None:
        pedidos.append(("analisis", {"paralelo": "CCC3003-01", "bloque": malo}))
    for ruta, cuerpo in pedidos:
        r = c.post(f"{url}/{ruta}", json=cuerpo)
        assert r.status_code == 422 and r.json()["detail"], (ruta, r.text)
    assert c.get(f"{url}/salas-libres", params={"bloque": str(malo)}).status_code == 422


@pytest.mark.parametrize("ruta,cuerpo", [
    ("sugerencias", {**CCC, "otra": 1}), ("sugerencias", {**CCC, "reubicar": "si"}), ("simular", {**CCC}),
    ("simular", {**CCC, "destino": 3, "forma": "todo"}), ("simular", {**CCC, "destino": 3, "salaDestino": 0}),
    ("analisis", {"paralelo": 5}), ("choques", {"clases": [{"fila": -1, "columna": 3}]}),
    ("choques", {"clases": [{"fila": 2}]})])
def test_cuerpo_mal_formado(c, url, ruta, cuerpo) -> None:
    assert c.post(f"{url}/{ruta}", json=cuerpo).status_code == 422


def test_un_texto_que_no_cabe_en_utf8(c, url) -> None:
    cuerpo = json.dumps({**CCC, "paralelo": "\ud800"})
    assert c.post(f"{url}/sugerencias", content=cuerpo, headers={"content-type": "application/json"}).status_code == 422


def test_el_id_de_bloque_puede_llegar_como_texto(c, url) -> None:
    assert _ok(c.post(f"{url}/sugerencias", json={**CCC, "bloqueDesde": "1"})) == _ok(c.post(f"{url}/sugerencias", json=CCC))


def test_paralelo_fuera_de_las_listas(c, url_a) -> None:
    m = _error(c.post(f"{url_a}/analisis", json={"paralelo": "AAA1001-03"}), 422, "paralelo_excluido")
    assert "Álgebra Inventada" in m and "CursosYProfes" in m


# --- Ninguna consulta cambia nada ---


def test_las_consultas_no_cambian_el_escenario(tmp_path) -> None:
    almacen = Almacen(tmp_path)
    app = FastAPI()
    instalar(app, almacen, _importar)
    c = TestClient(app, raise_server_exceptions=False)
    url = crear_b(c)
    predecir(c, url, 1)
    ide = url.rsplit("/", 1)[1]
    archivo = tmp_path / f"{ide}.json"
    e = almacen.obtener(ide)
    compartidos = (e.contexto, e.catalogo, e.config_motor, e.recursos, e.trabajo, e.vigencia, e.importacion)
    antes, copia = archivo.read_bytes(), copy.deepcopy(compartidos)
    # Con el candado tomado: ninguna consulta lo espera.
    with almacen.cambio(ide, 2):
        respuestas = [c.get(url), c.get(f"{url}/vigencia"), c.get(f"{url}/diagnosticos"),
                      c.get(f"{url}/diagnosticos/combinaciones", params={"asignaturas": ["AAA1001", "BBB2002"]}),
                      c.get(f"{url}/diagnosticos/reparto", params={"asignatura": "AAA1001"}),
                      c.get(f"{url}/salas-libres", params={"bloque": 24}), c.post(f"{url}/choques", json={}),
                      c.post(f"{url}/sugerencias", json=CCC), c.post(f"{url}/analisis", json={"paralelo": "CCC3003-01"}),
                      c.post(f"{url}/simular", json={**CCC, "destino": 14}),
                      c.post(f"{url}/simular", json={**CCC, "destino": 14, "forma": "afectados"})]
    for r in respuestas:
        assert _ok(r)["version"] == 2
        for dato in ("asignaciones", "AAA1001, BBB2002", '"datos"', '"fotografia":[[', '"indice"'):
            assert dato not in r.text
    assert archivo.read_bytes() == antes and compartidos == copia
    assert almacen.obtener(ide) is e


def test_un_escenario_que_no_existe(c) -> None:
    for r in (c.get("/escenarios/" + "0" * 32 + "/vigencia"), c.post("/escenarios/abc/sugerencias", json=CCC)):
        _error(r, 404, "escenario_no_encontrado")
    _error(cliente(None).get("/escenarios/" + "0" * 32 + "/diagnosticos"), 503, "sin_carpeta")
