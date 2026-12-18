"""Las consultas que pidió la interfaz (Sesión 13e, specs/consultas-interfaz), por HTTP y con datos inventados.

Un bloque de pruebas por punto de la ficha (1 a 15). Todas son de solo lectura: ninguna sube la versión.
"""

from __future__ import annotations

import pytest

from apoyo_escenario import alterar, cliente, crear_b, importar, leer_b, planilla_b, predecir
from apoyo_importacion import PLANILLA_A
from app.escenarios.almacen import Almacen
from motor.recursos import separar_iniciales
from motor.diagnosticos import alumnos_con_clase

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


def _escenario(c, cambios, prediccion=True, **hojas):
    """El escenario B con celdas cambiadas, ``{(fila, columna): [valores]}``."""
    h = leer_b("horario.json")
    for (f, col), valores in cambios.items():
        h[f][col:col + len(valores)] = valores
    u = "/escenarios/" + importar(c, planilla_b(HorariosYSalas=h, **hojas)).json()["escenarioId"]
    if prediccion:
        assert predecir(c, u, 1).status_code == 200
    return u


# --- 1. Todos los choques por par ---


def test_1_pares_incluye_los_de_choques_top(c, url) -> None:
    e = _ok(c.get(url))
    r = _ok(c.get(f"{url}/choques/pares"))
    assert (r["escenarioId"], r["version"], r["replicas"]) == (e["escenarioId"], e["version"], 1)
    top = e["fotografia"]["resumen"]["choquesTop"]  # ya dividido por R (= 1)
    propios = [{k: v for k, v in x.items() if k != "servicio"} for x in r["pares"] if not x["servicio"]]
    assert top and propios[:10] == top


def test_1_pares_de_servicio_y_sin_fotografia(c, tmp_path) -> None:
    # DDD4004-XX, de servicio, en Ma 1-2 junto a MAT1000-XX; en la fotografía guardada, dos alumnos llevan
    # los dos. choquesTop omite ese par; la lista, no.
    u = _escenario(c, {(9, 8): ["DDD4004-XX", "CATEDRA", "", "S2", 20]}, prediccion=False)
    _error(c.get(f"{u}/choques/pares"), 409, "sin_fotografia")
    assert predecir(c, u, 1).status_code == 200

    def dos_de_servicio(d):
        d["fotografia"]["alumnos"][:2] = [["MAT1000-XX", "DDD4004-XX"]] * 2

    c = alterar(tmp_path, u, dos_de_servicio)
    assert _ok(c.get(f"{u}/vigencia"))["alDia"]
    pares = _ok(c.get(f"{u}/choques/pares"))["pares"]
    assert [x for x in pares if x["servicio"]] == [
        {"a": "DDD4004-XX", "b": "MAT1000-XX", "alumnos": 2, "servicio": True,
         "bloques": [{"idBloque": 7, "bloque": "Ma 1 - 2", "alumnos": 2}]}]
    assert all({x["a"], x["b"]} != {"DDD4004-XX", "MAT1000-XX"}
               for x in _ok(c.get(u))["fotografia"]["resumen"]["choquesTop"])


# --- 2 y 5. Diagnósticos: sobrecupo por clase y si hay datos ---


def test_2_sobrecupo_por_clase(c) -> None:
    u = _escenario(c, {(3, 17): [26], (2, 7): [41]})  # CCC3003-1 en S3 (20) y AAA1001-1 en S1 (40)
    d = _ok(c.get(f"{u}/diagnosticos"))["distribucion"]
    assert d["sobrecupo"] == {"clases": 2, "alumnos": 7}  # el campo de antes, igual
    assert d["sobrecupoPorClase"] == [
        {"paralelo": "AAA1001-01", "bloque": 0, "fila": 2, "columna": 3, "est": 41, "capacidad": 40, "faltan": 1},
        {"paralelo": "CCC3003-01", "bloque": 1, "fila": 3, "columna": 13, "est": 26, "capacidad": 20, "faltan": 6}]


def test_5_hay_datos(c, url, url_a) -> None:
    assert _ok(c.get(f"{url_a}/diagnosticos"))["hayDatos"] == {
        "disponibilidad": True, "horasMallas": True, "capacidades": True, "semestres": True, "carreras": True,
        "listaSemestre": True, "paralelosCursos": True}
    b = _ok(c.get(f"{url}/diagnosticos"))["hayDatos"]
    assert (b["disponibilidad"], b["capacidades"], b["listaSemestre"], b["paralelosCursos"]) == (True, True, False, False)
    # Sin columnas de disponibilidad ni capacidades: los dos controles dan 0 y hayDatos lo dice.
    u = _escenario(c, {(1, 18): ["", ""], (0, 4): [""], (0, 9): [""], (0, 14): [""]}, prediccion=False)
    d = _ok(c.get(f"{u}/diagnosticos"))
    assert (d["hayDatos"]["disponibilidad"], d["hayDatos"]["capacidades"]) == (False, False)
    assert d["profesores"] == [] and d["distribucion"]["sobrecupo"] == {"clases": 0, "alumnos": 0}


# --- 3, 4 y 6. Campos de catalogo.entradas y salas ---


def test_3_est_de_cada_clase(c, url_a) -> None:
    u = _escenario(c, {(3, 17): [33], (2, 12): [""]}, prediccion=False)
    entradas = {(x["fila"], x["columna"]): x for x in _ok(c.get(u))["catalogo"]["entradas"]}
    assert (entradas[(3, 13)]["est"], entradas[(2, 3)]["est"], entradas[(2, 8)]["est"]) == (33, 20, None)
    replica = next(x for x in _ok(c.get(url_a))["catalogo"]["entradas"] if x["replica"])
    assert replica["est"] == 20  # el Est. de su propia celda


def test_4_y_6_replica_y_genesis_de_cada_sala(c, url_a) -> None:
    salas = _ok(c.get(url_a))["salas"]
    assert [(s["nombre"], s["replicaDe"], s["genesis"]) for s in salas] == [
        ("IBC 2-C", None, False), ("IBC 2-B", 4, False), ("LAB 1", None, False), ("Sala grande", None, False)]
    u = _escenario(c, {(0, 5): ["GENESIS"], (0, 15): ["genesis"]}, prediccion=False)
    assert [s["genesis"] for s in _ok(c.get(u))["salas"]] == [True, False, True]


# --- 7 y 8. Tipo de cada profesor y bloques donde no puede ---


def test_7_tipo_de_profesor(c, url, url_a) -> None:
    tipos = {p["sigla"]: p["tipo"] for p in _ok(c.get(url_a))["profesores"]}
    assert tipos == {"A": "PLANTA", "B": "AGREGADO", "C": "PLANTA", "D": "PLANTA", "E": "PLANTA"}
    # B no tiene DIRECTORIO: sale de la columna de disponibilidad (E solo en «Agregados»).
    tipos_b = {p["sigla"]: p["tipo"] for p in _ok(c.get(url))["profesores"]}
    assert tipos_b == {"A": "PLANTA", "B": "PLANTA", "C": "PLANTA", "D": "PLANTA", "E": "AGREGADO"}


def test_8_bloques_donde_no_puede(c, url) -> None:
    h = leer_b("horario.json")
    profesores = {p["sigla"]: p for p in _ok(c.get(url))["profesores"]}
    for sigla, p in profesores.items():
        esperado = [b for b, f in enumerate(h[2:]) if sigla not in separar_iniciales(f[18]) + separar_iniciales(f[19])]
        assert p["noPuede"] == esperado, sigla
    assert profesores["E"]["noPuede"] and 1 not in profesores["E"]["noPuede"]
    sin_columnas = _escenario(c, {(1, 18): ["", ""]}, prediccion=False)
    assert all(p["noPuede"] == [] for p in _ok(c.get(sin_columnas))["profesores"])


# --- 9. Análisis sin destinos ---


def test_9_analisis_sin_destinos(c, url) -> None:
    pedido = {"paralelo": "CCC3003-01", "bloque": 1}
    con = _ok(c.post(f"{url}/analisis", json=pedido))
    sin = _ok(c.post(f"{url}/analisis", json={**pedido, "destinos": False}))
    assert con["analisis"]["sugerencias"] and sin["analisis"]["sugerencias"] is None
    assert {k: v for k, v in sin["analisis"].items() if k != "sugerencias"} == \
        {k: v for k, v in con["analisis"].items() if k != "sugerencias"}
    assert _ok(c.post(f"{url}/analisis", json={**pedido, "destinos": True})) == con
    assert c.post(f"{url}/analisis", json={**pedido, "destinos": 0}).status_code == 422


# --- 10. Valores por defecto de la predicción ---


def test_10_parametros_por_defecto(c) -> None:
    u = crear_b(c)
    antes = _ok(c.get(f"{u}/prediccion"))
    assert antes["parametrosPorDefecto"] == antes["parametros"] and antes["prediccion"] is None
    assert predecir(c, u, 1).status_code == 200
    despues = _ok(c.get(f"{u}/prediccion"))
    assert despues["parametrosPorDefecto"] == antes["parametrosPorDefecto"]
    assert despues["parametros"]["N_SIMULACIONES"] == 1 != despues["parametrosPorDefecto"]["N_SIMULACIONES"]


def test_10_generar_responde_todo_lo_que_trae_leer(c) -> None:
    """La pantalla Predicción lee con la misma guarda el GET y el POST con parámetros: lo que trae el
    primero tiene que venir en el segundo (revisión de planificación de la 16c4, 2026-12-18)."""
    u = crear_b(c)
    leida = _ok(c.get(f"{u}/prediccion"))
    generada = _ok(predecir(c, u, 1))
    assert set(leida) <= set(generada)
    assert generada["parametrosPorDefecto"] == leida["parametrosPorDefecto"]
    assert _ok(c.get(f"{u}/prediccion")) == {k: generada[k] for k in leida}


# --- 11. Combinaciones de asignaturas sin carrera en común ---


@pytest.mark.parametrize(("asignaturas", "esperado"), [
    (["BBB2002", "CCC3003"], True), (["AAA1001", "BBB2002"], False), (["AAA1001", "CCC3003", "BBB2002"], True),
    (["DDD4004", "CCC3003"], False),  # DDD4004 no tiene carrera: no cuenta
    (["BBB2002", "CCC3003", "ZZZ0000"], True),  # la desconocida no cuenta
])
def test_11_sin_carrera_comun(c, url, asignaturas, esperado, tmp_path) -> None:
    def con_carreras(d):
        d["importacion"]["datos"]["listas"]["carreras"] = {"AAA1001": ["ICI", "ICD"], "BBB2002": ["ICI"],
                                                          "CCC3003": ["ICD"]}

    c2 = alterar(tmp_path, url, con_carreras)
    r = _ok(c2.get(f"{url}/diagnosticos/combinaciones", params={"asignaturas": asignaturas}))
    assert r["combinaciones"]["sinCarreraComun"] is esperado


# --- 12. Salas Génesis libres de cada bloque ---


def test_12_genesis_libres(c) -> None:
    u = _escenario(c, {(0, 5): ["GENESIS"], (0, 15): ["GENESIS"]}, prediccion=False)
    r = _ok(c.get(f"{u}/genesis-libres"))
    por_bloque = {x["bloque"]: [s["nombre"] for s in x["salas"]] for x in r["bloques"]}
    assert len(por_bloque) == 35
    assert por_bloque[0] == ["S3"] and por_bloque[1] == [] and por_bloque[2] == ["S3", "S1"]
    libres = _ok(c.get(f"{u}/salas-libres", params={"bloque": 2}))["salas"]
    assert [s for s in libres if s["genesis"]] == next(x["salas"] for x in r["bloques"] if x["bloque"] == 2)


def test_12_lee_la_grilla_editada(c) -> None:
    u = _escenario(c, {(0, 5): ["GENESIS"]})
    v = _ok(c.get(u))["version"]
    _ok(c.post(f"{u}/cambios", json={"version": v, "cambio": {"tipo": "agregar", "paralelo": "DDD4004-1",
                                                               "actividad": "AYUDANTIA", "destino": 2, "salaDestino": 4}}))
    r = _ok(c.get(f"{u}/genesis-libres"))
    assert next(x["salas"] for x in r["bloques"] if x["bloque"] == 2) == []


# --- 13. Alumnos de unas asignaturas que ya tienen clase en cada bloque ---


def test_13_alumnos_con_clase(c, url, tmp_path) -> None:
    r = _ok(c.get(f"{url}/alumnos-con-clase", params={"asignaturas": ["CCC3003", "XYZ9999"]}))
    e = Almacen(tmp_path).obtener(url.rsplit("/", 1)[1])
    esperado = alumnos_con_clase(e.catalogo, e.contexto["indice"], e.contexto["fotografia"], ["CCC3003"])
    assert r["total"] == esperado["total"] == 4  # los alumnos 2, 3, 4 y 7 piden CCC3003
    assert r["porBloque"] == [{"bloque": b, "alumnos": n} for b, n in esperado["porBloque"].items()]
    assert r["sinParalelos"] == ["XYZ9999"] and r["replicas"] == 1
    assert {"bloque": 1, "alumnos": 4} in r["porBloque"]  # CCC3003-1 está en Lu 3-4
    vacio = _ok(c.get(f"{url}/alumnos-con-clase", params={"asignaturas": ["XYZ9999"]}))
    assert (vacio["total"], vacio["porBloque"]) == (0, [])


def test_13_sin_fotografia(c) -> None:
    u = crear_b(c)
    _error(c.get(f"{u}/alumnos-con-clase", params={"asignaturas": ["CCC3003"]}), 409, "sin_fotografia")


# --- 14. Candidatos para agregar una clase ---


def test_14_candidatos(c, url_a) -> None:
    r = _ok(c.get(f"{url_a}/agregar/candidatos"))
    assert [x["paralelo"] for x in r["sinHorario"]] == ["BBB2002-02", "OTR7007-01"]
    assert r["sinHorario"][0] == {"paralelo": "BBB2002-02", "texto": "BBB2002-2", "asignatura": "BBB2002",
                                  "faltan": {"CATEDRA": 4, "LABORATORIO": 2}, "totalFaltante": 6, "mallas": "presente"}
    assert r["sinHorario"][1]["mallas"] == "ausente"
    assert [x["paralelo"] for x in r["faltanHoras"]] == ["AAA1001-02", "CCC3003-01", "AAA1001-01", "BBB2002-01",
                                                          "DDD4004-01"]
    assert r["prestacionSinHorario"] == []


# --- 15. Verificación previa de agregar ---


def test_15_simular_agregar_es_lo_que_da_agregar(c, url) -> None:
    pedido = {"paralelo": "DDD4004-1", "actividad": "AYUDANTIA", "destino": 20, "salaDestino": 4}
    antes = _ok(c.get(url))
    s = _ok(c.post(f"{url}/agregar/simular", json=pedido))
    assert _ok(c.get(url))["version"] == antes["version"]  # no guarda
    assert (s["paralelo"], s["actividad"], s["existente"], s["salaDestino"]) == ("DDD4004-01", "AYUDANTIA", True, 4)
    assert s["antes"] == antes["fotografia"]["resumen"]
    assert s["delta"] == s["despues"]["alumnosConChoque"] - s["antes"]["alumnosConChoque"]
    sin_sala = _ok(c.post(f"{url}/agregar/simular", json={k: x for k, x in pedido.items() if k != "salaDestino"}))
    libres = _ok(c.get(f"{url}/salas-libres", params={"bloque": 20}))["salas"]
    assert sin_sala["salaDestino"] == libres[0]["columna"]  # la primera libre, como /simular
    v = _ok(c.post(f"{url}/cambios", json={"version": antes["version"], "cambio": {"tipo": "agregar", **pedido}}))
    assert v["fotografia"]["resumen"] == s["despues"]


@pytest.mark.parametrize(("pedido", "estado", "codigo"), [
    ({"paralelo": "DDD4004-1", "actividad": "CATEDRA", "destino": 0, "salaDestino": 4}, 422, "sala_no_disponible"),
    # Una actividad que el cambio ``agregar`` no acepta es el 422 de FastAPI, como en ``/cambios`` (revisión, H1).
    ({"paralelo": "DDD4004-1", "actividad": "CANTO", "destino": 2, "salaDestino": 4}, 422, None),
    ({"paralelo": "DDD4004-1", "actividad": "ayudantia", "destino": 2, "salaDestino": 4}, 422, None),
    ({"paralelo": "AAA1001-1", "actividad": "AYUDANTIA", "destino": 0}, 422, "movimiento_invalido"),  # ya tiene clase ahí
    ({"paralelo": "FIN100-1401", "actividad": "CATEDRA", "destino": 2, "salaDestino": 4}, 422, "paralelo_invalido"),
    ({"paralelo": "DDD4004-1", "actividad": "CATEDRA", "destino": 1}, 422, "sin_sala_libre"),
    ({"paralelo": "DDD4004-1", "actividad": "CATEDRA", "destino": 35}, 422, None),
])
def test_15_errores(c, url, pedido, estado, codigo) -> None:
    r = c.post(f"{url}/agregar/simular", json=pedido)
    assert r.status_code == estado, r.text
    if codigo:
        assert r.json()["codigo"] == codigo


def test_15_sin_fotografia(c) -> None:
    u = crear_b(c)
    _error(c.post(f"{u}/agregar/simular", json={"paralelo": "DDD4004-1", "actividad": "CATEDRA", "destino": 2}),
           409, "sin_fotografia")


# --- Solo lectura ---


def test_ninguna_consulta_nueva_sube_la_version(c, url) -> None:
    v = _ok(c.get(url))["version"]
    for r in (c.get(f"{url}/choques/pares"), c.get(f"{url}/genesis-libres"), c.get(f"{url}/agregar/candidatos"),
              c.get(f"{url}/alumnos-con-clase", params={"asignaturas": ["AAA1001"]}),
              c.post(f"{url}/analisis", json={"paralelo": "CCC3003-01", "destinos": False}),
              c.post(f"{url}/agregar/simular", json={"paralelo": "DDD4004-1", "actividad": "CATEDRA", "destino": 2})):
        assert _ok(r)["version"] == v
    assert _ok(c.get(url))["version"] == v


# --- Revisión independiente (specs/consultas-interfaz, «Revisión») ---


def _cambio(c, u, **cambio):
    return c.post(f"{u}/cambios", json={"version": _ok(c.get(u))["version"], "cambio": cambio})


def test_revision_simular_agregar_acepta_lo_mismo_que_el_cambio(c, url) -> None:
    """H1: lo que se simula se puede aplicar tal cual, y lo que el cambio rechaza no se simula."""
    for actividad in ("ayudantia", "Ayudantía", "CANTO", ""):
        pedido = {"paralelo": "DDD4004-1", "actividad": actividad, "destino": 20, "salaDestino": 4}
        assert c.post(f"{url}/agregar/simular", json=pedido).status_code == 422, actividad
        assert _cambio(c, url, tipo="agregar", **pedido).status_code == 422, actividad
    for actividad in ("CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"):
        pedido = {"paralelo": "DDD4004-1", "actividad": actividad, "destino": 20, "salaDestino": 4}
        assert _ok(c.post(f"{url}/agregar/simular", json=pedido))["actividad"] == actividad


def test_revision_las_consultas_nuevas_leen_la_grilla_editada(c) -> None:
    """Cada dato nuevo que sale de la grilla cambia con una edición (la sesión lo probó en ``genesis-libres``)."""
    u = _escenario(c, {(3, 17): [26]})  # CCC3003-1 con 26 en S3 (20), en Lu 3-4
    simular = {"paralelo": "CCC3003-1", "actividad": "AYUDANTIA", "destino": 2, "salaDestino": 4}

    def ahora():
        e = _ok(c.get(u))
        return {"est": {(x["fila"], x["columna"]): x["est"] for x in e["catalogo"]["entradas"]
                        if x["paralelo"] == "CCC3003-01" and x["bloque"] in (1, 2)},
                "sobrecupo": _ok(c.get(f"{u}/diagnosticos"))["distribucion"]["sobrecupoPorClase"],
                "noPuedeEva": next(p["noPuede"] for p in e["profesores"] if p["sigla"] == "E"),
                "pares": _ok(c.get(f"{u}/choques/pares"))["pares"],
                "conClase": {x["bloque"]: x["alumnos"] for x in _ok(c.get(
                    f"{u}/alumnos-con-clase", params={"asignaturas": ["CCC3003"]}))["porBloque"]},
                "simular": c.post(f"{u}/agregar/simular", json=simular)}

    a = ahora()
    assert a["est"] == {(3, 13): 26}
    assert a["sobrecupo"] == [{"paralelo": "CCC3003-01", "bloque": 1, "fila": 3, "columna": 13, "est": 26,
                               "capacidad": 20, "faltan": 6}]
    assert [(x["a"], x["b"], x["bloques"][0]["idBloque"]) for x in a["pares"]] == [("AAA1001-02", "CCC3003-01", 1)]
    assert a["conClase"][1] == 4 and 2 not in a["conClase"] and 2 in a["noPuedeEva"]
    assert a["simular"].status_code == 200

    _ok(_cambio(c, u, tipo="mover", paralelo="CCC3003-01", bloqueDesde=1, destino=2, salaDestino=4))  # a Lu 5-6, S1 (40)
    b = ahora()
    assert b["est"] == {(4, 3): 26} and b["sobrecupo"] == [] and b["pares"] == []
    assert b["conClase"][2] == 4 and b["conClase"][1] < 4
    _error(b["simular"], 422, "sala_no_disponible")  # S1 ya está ocupada en Lu 5-6

    _ok(_cambio(c, u, tipo="disponibilidad", sigla="E", bloque=2))
    assert 2 not in ahora()["noPuedeEva"]

    _ok(_cambio(c, u, tipo="sala", paralelo="CCC3003-01", bloque=2, columna=3, salaDestino=14))  # de vuelta a S3
    d = ahora()
    assert d["sobrecupo"] == [{"paralelo": "CCC3003-01", "bloque": 2, "fila": 4, "columna": 13, "est": 26,
                               "capacidad": 20, "faltan": 6}]
    _error(d["simular"], 422, "movimiento_invalido")  # S1 está libre, pero CCC3003-1 ya tiene clase en Lu 5-6


def test_revision_candidatos_sin_prediccion_y_con_la_grilla_editada(c) -> None:
    u = "/escenarios/" + importar(c, PLANILLA_A.read_bytes()).json()["escenarioId"]
    sin_prediccion = _ok(c.get(f"{u}/agregar/candidatos"))
    assert [x["paralelo"] for x in sin_prediccion["sinHorario"]] == ["BBB2002-02", "OTR7007-01"]
    assert c.post(f"{u}/prediccion", json={"version": 1}).status_code == 200
    con_prediccion = _ok(c.get(f"{u}/agregar/candidatos"))
    assert {k: v for k, v in con_prediccion.items() if k != "version"} == \
        {k: v for k, v in sin_prediccion.items() if k != "version"}
    _ok(_cambio(c, u, tipo="agregar", paralelo="BBB2002-2", actividad="CATEDRA", destino=30, salaDestino=4))
    r = _ok(c.get(f"{u}/agregar/candidatos"))
    assert [x["paralelo"] for x in r["sinHorario"]] == ["OTR7007-01"]
    suyo = next(x for x in r["faltanHoras"] if x["paralelo"] == "BBB2002-02")
    assert (suyo["faltan"], suyo["totalFaltante"]) == ({"CATEDRA": 2, "LABORATORIO": 2}, 4)


def test_revision_unidades_con_varias_replicas(c) -> None:
    """Con R = 1 no se distingue un alumno simulado de uno ya dividido por R: aquí R = 4."""
    u, replicas = crear_b(c), 4
    assert predecir(c, u, 1, N_SIMULACIONES=replicas).status_code == 200
    e = _ok(c.get(u))
    resumen = e["fotografia"]["resumen"]
    assert (resumen["replicas"], resumen["alumnos"]) == (replicas, 9)  # 36 alumnos simulados
    pares = _ok(c.get(f"{u}/choques/pares"))
    top = resumen["choquesTop"]
    assert pares["replicas"] == replicas and top
    # Alumnos simulados: divididos por R son los de choquesTop, par por par y bloque por bloque.
    assert [(x["a"], x["b"], x["alumnos"] / replicas, [(b["idBloque"], b["alumnos"] / replicas) for b in x["bloques"]])
            for x in pares["pares"]] == \
        [(x["a"], x["b"], x["alumnos"], [(b["idBloque"], b["alumnos"]) for b in x["bloques"]]) for x in top]
    assert all(isinstance(x["alumnos"], int) for x in pares["pares"])
    con_clase = _ok(c.get(f"{u}/alumnos-con-clase", params={"asignaturas": ["CCC3003"]}))
    assert (con_clase["replicas"], con_clase["total"]) == (replicas, 4 * replicas)  # 4 alumnos la piden
    assert {"bloque": 1, "alumnos": 4 * replicas} in con_clase["porBloque"]
    # Ya dividido por R: el «antes» es el resumen de la fotografía.
    s = _ok(c.post(f"{u}/agregar/simular", json={"paralelo": "DDD4004-1", "actividad": "AYUDANTIA", "destino": 20}))
    assert s["antes"] == resumen and s["despues"]["alumnos"] == 9
    # Matrícula de la planilla: no depende de R.
    assert {x["est"] for x in e["catalogo"]["entradas"]} == {20}


def test_revision_el_tipo_de_directorio_llega_en_mayusculas(c) -> None:
    """La importación deja el TIPO en mayúsculas, como ``pfLeerDirectorio_``: «agregado» sí cuenta
    (pregunta 3 del SPEC). El DIRECTORIO manda sobre la columna de disponibilidad (E está en «Agregados»)."""
    directorio = [["Profesor", "Correo", "Tipo"], ["Ana", "", "agregado"], ["EVA", "", "Profesor de planta"]]
    u = "/escenarios/" + importar(c, planilla_b(DIRECTORIO=directorio)).json()["escenarioId"]
    tipos = {p["sigla"]: p["tipo"] for p in _ok(c.get(u))["profesores"]}
    assert tipos == {"A": "AGREGADO", "B": "PLANTA", "C": "PLANTA", "D": "PLANTA", "E": "PLANTA"}
