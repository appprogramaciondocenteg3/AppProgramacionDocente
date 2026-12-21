"""Pedidos cortos de las pantallas (Sesión 13h, specs/pedidos-pantallas), por HTTP y con datos inventados.

Un bloque por pedido (1 a 6, los de «Datos e interfaces» del SPEC) y, al final, las pruebas que comparan lo
que entregan el GET y el POST (o el PATCH) de cada forma que se amplió.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from apoyo_escenario import cliente, crear_b, importar, leer_b, planilla_b, predecir
from apoyo_importacion import PLANILLA_A
from app.escenarios.almacen import Almacen
from motor.cambios import fila_de_bloque
from motor.diagnosticos import conflictos_profesor_asig, profesores_asig

ACTIVIDADES = ["CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"]


@pytest.fixture
def c(tmp_path: Path) -> TestClient:
    return cliente(tmp_path)


@pytest.fixture
def url_a(c: TestClient) -> str:
    """La planilla A (R = 20) con su predicción."""
    u = "/escenarios/" + importar(c, PLANILLA_A.read_bytes()).json()["escenarioId"]
    assert c.post(f"{u}/prediccion", json={"version": 1}).status_code == 200
    return u


@pytest.fixture
def url_r3(c: TestClient) -> str:
    """El escenario B con 3 réplicas: una división de más o de menos se nota."""
    u = crear_b(c)
    assert predecir(c, u, 1, N_SIMULACIONES=3).status_code == 200
    return u


def _ok(r: Any) -> Any:
    assert r.status_code == 200, r.text
    return r.json()


def _mal_formado(r: Any) -> str:
    """El 422 de validación: ``detail`` como antes, y además ``codigo`` y ``mensaje``."""
    assert r.status_code == 422, r.text
    d = r.json()
    assert list(d) == ["detail", "codigo", "mensaje"] and d["detail"] and d["codigo"] == "pedido_mal_formado"
    mensaje: str = d["mensaje"]
    assert mensaje.startswith("Pedido mal formado: ")
    return mensaje


def _escenario(tmp_path: Path, url: str) -> Any:
    return Almacen(tmp_path).obtener(url.rsplit("/", 1)[1])


# --- 1. El profesor de la clase que se agrega (agregar/estimacion) ---


def test_1_profesor_por_actividad(c, url_a) -> None:
    r = _ok(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "AAA1001-02"}))
    p = r["profesorDeLaClase"]
    assert list(p) == ACTIVIDADES
    assert p["AYUDANTIA"] == {"profesores": [], "conflictos": []}  # una ayudantía no tiene profesor
    cat = p["CATEDRA"]
    assert cat["profesores"] == ["ANA PEREZ"]
    assert [x["bloque"] for x in cat["conflictos"]] == [0, 10, 17]
    (ocupado,) = cat["conflictos"][0]["conflictos"]
    assert ocupado["codigo"] == "ocupado" and ocupado["tipo"] == "duro" and ocupado["profesor"] == "ANA PEREZ"
    assert ocupado["paralelos"] and ocupado["texto"].startswith("ANA PEREZ ya hace clases en ese bloque (")
    (no_puede,) = cat["conflictos"][2]["conflictos"]
    assert (no_puede["codigo"], no_puede["tipo"]) == ("no_disponible", "blando")


def test_1_es_lo_que_da_el_motor(c, url_a, tmp_path) -> None:
    """Para cada paralelo y actividad, ``profesores_asig`` y ``conflictos_profesor_asig`` (modo v07) en cada
    bloque de la grilla, con la columna Profesores de CursosYProfes. Los dos tienen paridad (Sesión 12)."""
    e = _escenario(tmp_path, url_a)
    cursos = e.datos["listas"]["profesoresCursos"]
    for paralelo in ("AAA1001-02", "BBB2002-02", "CCC3003-01", "DDD4004-01"):
        r = _ok(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": paralelo}))
        for a in ACTIVIDADES:
            esperado = [{"bloque": b, "conflictos": x} for b in range(35) if fila_de_bloque(e.grilla, b) >= 0
                        and (x := conflictos_profesor_asig(b, paralelo, a, e.catalogo, e.recursos, e.config_motor,
                                                           cursos, modo="v07"))]
            assert r["profesorDeLaClase"][a] == {
                "profesores": profesores_asig(paralelo, a, e.catalogo, e.recursos, e.config_motor, cursos),
                "conflictos": esperado}, (paralelo, a)


def test_1_sin_clases_tambien_trae_el_profesor(c, url_a) -> None:
    """BBB2002-02 no tiene clases: no se estima, pero su profesor sale de CursosYProfes."""
    r = _ok(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "BBB2002-02"}))
    assert (r["existente"], r["bloques"]) == (False, None)
    assert r["profesorDeLaClase"]["CATEDRA"]["profesores"] == ["DANIEL SOTO"]
    assert [x["bloque"] for x in r["profesorDeLaClase"]["CATEDRA"]["conflictos"]] == [1, 17]


# --- 2. deltaChoques en agregar/simular ---


def test_2_delta_choques_ya_dividido(c, url_r3) -> None:
    antes = _ok(c.get(url_r3))["fotografia"]["resumen"]
    s = _ok(c.post(f"{url_r3}/agregar/simular", json={"paralelo": "CCC3003-01", "actividad": "CATEDRA", "destino": 0}))
    assert s["antes"]["replicas"] == 3 and s["antes"]["choques"] == antes["choques"] == 1
    assert s["deltaChoques"] == s["despues"]["choques"] - s["antes"]["choques"] == 3


def test_2_campos_anteriores_iguales(c, url_r3) -> None:
    s = _ok(c.post(f"{url_r3}/agregar/simular", json={"paralelo": "CCC3003-01", "actividad": "CATEDRA", "destino": 0}))
    assert list(s) == ["escenarioId", "version", "paralelo", "actividad", "existente", "antes", "despues", "delta",
                       "deltaVentanas", "deltaDesbalance", "salaDestino", "segundos", "deltaChoques"]


# --- 3. Las salas libres de cada bloque en agregar/estimacion ---


@pytest.mark.parametrize("estudiantes", [None, 20, 45])
def test_3_salas_son_las_de_salas_libres(c, url_a, estudiantes) -> None:
    extra = {} if estudiantes is None else {"estudiantes": estudiantes}
    r = _ok(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "AAA1001-02", **extra}))
    assert [x["bloque"] for x in r["salasLibres"]] == [x["bloque"] for x in r["bloques"]]  # donde no tiene clase
    for x in r["salasLibres"]:
        una = _ok(c.get(f"{url_a}/salas-libres", params={"bloque": x["bloque"], **extra}))
        assert x == {"bloque": una["bloque"], "salas": una["salas"]}
    assert any(x["salas"] for x in r["salasLibres"]) and any(not x["salas"] for x in r["salasLibres"])


def test_3_sin_clases_son_todos_los_bloques_de_la_grilla(c, url_a, tmp_path) -> None:
    e = _escenario(tmp_path, url_a)
    r = _ok(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "BBB2002-02"}))
    assert r["bloques"] is None
    assert [x["bloque"] for x in r["salasLibres"]] == [b for b in range(35) if fila_de_bloque(e.grilla, b) >= 0]


def test_3_campos_anteriores_iguales_y_errores(c, url_a) -> None:
    r = _ok(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "AAA1001-02"}))
    assert list(r) == ["escenarioId", "version", "replicas", "paralelo", "existente", "bloques", "salasLibres",
                       "profesorDeLaClase"]
    for malo in ("-1", "x", "1000001"):
        _mal_formado(c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "AAA1001-02", "estudiantes": malo}))
    assert c.get(f"{url_a}/agregar/estimacion", params={"paralelo": "BBB2002-1"}).status_code == 200
    assert _ok(c.get(url_a))["version"] == 2  # consultar no cambia la versión


# --- 4. Un pedido mal formado responde {codigo, mensaje} ---


def test_4_horas_por_bloque_invalidas(c) -> None:
    url = crear_b(c)
    casos = [({"version": 1, "horasPorBloque": 0}, "horasPorBloque tiene que ser mayor que 0."),
             ({"version": 1, "horasPorBloque": -2}, "horasPorBloque tiene que ser mayor que 0."),
             ({"version": 1, "horasPorBloque": "1,5"}, "horasPorBloque tiene que ser un número."),
             ({"version": 1, "horasPorBloque": True}, "horasPorBloque tiene que ser un número."),
             ({"version": 1}, "Indica usarBusquedaLocal, horasPorBloque o quitarHorasPorBloque."),
             ({"horasPorBloque": 1.5}, "Falta version."),
             ({"version": 1, "horas": 1.5}, "horas no se acepta en este pedido.")]
    for cuerpo, mensaje in casos:
        assert _mal_formado(c.patch(f"{url}/configuracion", json=cuerpo)).endswith(mensaje), cuerpo
    infinito = c.patch(f"{url}/configuracion", content='{"version": 1, "horasPorBloque": Infinity}',
                       headers={"content-type": "application/json"})
    assert _mal_formado(infinito).endswith("horasPorBloque tiene que ser un número finito.")
    assert _ok(c.get(url))["version"] == 1


def test_4_mas_de_20_nombres(c, url_r3) -> None:
    v = _ok(c.get(url_r3))["version"]
    r = c.post(f"{url_r3}/cambios", json={"version": v, "cambio": {
        "tipo": "profesor", "paralelo": "AAA1001-01", "actividad": "CATEDRA", "profesores": [f"P{i}" for i in range(21)]}})
    assert _mal_formado(r) == "Pedido mal formado: profesores admite como máximo 20 elementos."
    assert _ok(c.get(url_r3))["version"] == v


def test_4_otros_casos(c, url_r3) -> None:
    v = _ok(c.get(url_r3))["version"]
    nombre = {"tipo": "profesor", "paralelo": "AAA1001-01", "actividad": "CATEDRA", "profesores": ["ANA", 3]}
    assert _mal_formado(c.post(f"{url_r3}/cambios", json={"version": v, "cambio": nombre})).endswith(
        "profesores[1] tiene que ser un texto.")
    otro = c.post(f"{url_r3}/cambios", json={"version": v, "cambio": {"tipo": "otro"}})
    assert _mal_formado(otro).endswith("cambio: tipo de cambio desconocido.")
    act = c.post(f"{url_r3}/agregar/simular", json={"paralelo": "CCC3003-01", "actividad": "Lab", "destino": 0})
    assert "actividad no es un valor válido" in _mal_formado(act)
    dos = c.post(f"{url_r3}/simular", json={"paralelo": "CCC3003-01"})
    assert _mal_formado(dos) == "Pedido mal formado: Falta bloqueDesde. Hay 1 error más."
    nan = c.request("POST", f"{url_r3}/prediccion", content=b'{"version": NaN}',
                    headers={"content-type": "application/json"})
    assert _mal_formado(nan).endswith("version tiene que ser un número entero.")


def test_4_un_error_de_negocio_no_cambia(c, url_r3) -> None:
    """Los 422 de las reglas siguen con su codigo y sin ``detail``."""
    r = c.get(f"{url_r3}/agregar/estimacion", params={"paralelo": "x"})
    assert (r.status_code, set(r.json())) == (422, {"codigo", "mensaje"})


# --- 5. Quitar horasPorBloque ---


def test_5_quitar_horas_por_bloque(c) -> None:
    url = crear_b(c)
    assert _ok(c.patch(f"{url}/configuracion", json={"version": 1, "horasPorBloque": 1.5}))["version"] == 2
    r = _ok(c.patch(f"{url}/configuracion", json={"version": 2, "quitarHorasPorBloque": True}))
    assert r["version"] == 3 and "horasPorBloque" not in r["configuracion"]
    carga = _ok(c.get(f"{url}/profesores/carga"))
    assert carga["horasPorBloque"] is None and all(f["horas"] is None for f in carga["carga"])
    # sin horas, quitar no cambia nada; null en horasPorBloque sigue siendo «no cambiar»
    assert _ok(c.patch(f"{url}/configuracion", json={"version": 3, "quitarHorasPorBloque": True}))["version"] == 3
    assert _ok(c.patch(f"{url}/configuracion", json={"version": 3, "horasPorBloque": 2}))["version"] == 4
    r = _ok(c.patch(f"{url}/configuracion", json={"version": 4, "horasPorBloque": None, "usarBusquedaLocal": True}))
    assert r["configuracion"]["horasPorBloque"] == 2


def test_5_quitar_errores(c) -> None:
    url = crear_b(c)
    assert _mal_formado(c.patch(f"{url}/configuracion", json={"version": 1, "quitarHorasPorBloque": False})).endswith(
        "Indica usarBusquedaLocal, horasPorBloque o quitarHorasPorBloque.")
    assert _mal_formado(c.patch(f"{url}/configuracion", json={
        "version": 1, "horasPorBloque": 2, "quitarHorasPorBloque": True})).endswith(
        "Indica horasPorBloque o quitarHorasPorBloque, no los dos.")
    assert _mal_formado(c.patch(f"{url}/configuracion", json={"version": 1, "quitarHorasPorBloque": 1})).endswith(
        "quitarHorasPorBloque tiene que ser verdadero o falso.")
    versiones = c.patch(f"{url}/configuracion", json={"version": 7, "quitarHorasPorBloque": True})
    assert versiones.status_code == 409 and versiones.json()["codigo"] == "version_desactualizada"


# --- 6. El tipo de quien tiene clases y no está en la tabla de siglas ---


def _planilla_sin_sigla(directorio: bool = True) -> bytes:
    """El escenario B con las clases de BETO a nombre de «ZOE NUEVA», que no está en la tabla de siglas
    (sigla B sigue siendo BETO) y, con ``directorio``, es planta en el DIRECTORIO. Datos inventados."""
    horario = leer_b("horario.json")
    for fila in horario:
        for i, v in enumerate(fila[:-1]):  # la última columna es la tabla sigla/profesor
            if v == "BETO":
                fila[i] = "Zoe Nueva"
    hojas: dict[str, list[list[Any]]] = {"HorariosYSalas": horario}
    if directorio:
        hojas["DIRECTORIO"] = [["Profesores", "Correos", "TIPO"], ["ZOE NUEVA", "zoe@ejemplo.invalid", "planta"]]
    return planilla_b(**hojas)


def test_6_el_caso_existe(c) -> None:
    """Comprobación del encargo: quien tiene clases sin sigla no está en ``profesores[]``, y la carga sí
    le da tipo por el DIRECTORIO."""
    d = importar(c, _planilla_sin_sigla()).json()
    url = f"/escenarios/{d['escenarioId']}"
    assert "profesor_sin_sigla" in [a["codigo"] for a in d["informe"]["avisos"]]
    assert "ZOE NUEVA" not in [p["nombre"] for p in d["profesores"]]
    carga = _ok(c.get(f"{url}/profesores/carga"))["carga"]
    assert [(f["sigla"], f["tipo"]) for f in carga if f["profesor"].upper() == "ZOE NUEVA"] == [("", "PLANTA")]
    assert d["profesoresSinSigla"] == [{"nombre": "Zoe Nueva", "tipo": "PLANTA"}]


def test_6_sin_directorio_tipo_vacio_y_sin_casos(c) -> None:
    d = importar(c, _planilla_sin_sigla(directorio=False)).json()
    assert d["profesoresSinSigla"] == [{"nombre": "Zoe Nueva", "tipo": ""}]
    assert importar(c, planilla_b()).json()["profesoresSinSigla"] == []


def test_6_sigue_la_correccion_del_profesor(c) -> None:
    """Si se corrige la actividad a alguien con sigla, deja de estar; deshacer lo devuelve."""
    d = importar(c, _planilla_sin_sigla()).json()
    url = f"/escenarios/{d['escenarioId']}"
    assert predecir(c, url, 1).status_code == 200
    r = _ok(c.post(f"{url}/cambios", json={"version": 2, "cambio": {
        "tipo": "profesor", "paralelo": "AAA1001-02", "actividad": "CATEDRA", "profesores": ["ANA"]}}))
    assert r["profesoresSinSigla"] == []
    assert _ok(c.post(f"{url}/deshacer", json={"version": 3}))["profesoresSinSigla"] == d["profesoresSinSigla"]


# --- Lo mismo por el GET y por el POST de cada forma ampliada ---


def test_escenario_igual_en_cada_ruta(c) -> None:
    """``profesoresSinSigla`` va en todas las rutas que entregan el escenario: importar, leer, cambios,
    deshacer y fotografía."""
    creado = importar(c, _planilla_sin_sigla()).json()
    url = f"/escenarios/{creado['escenarioId']}"
    assert predecir(c, url, 1).status_code == 200
    respuestas = [creado, _ok(c.get(url))]
    respuestas.append(_ok(c.post(f"{url}/cambios", json={"version": 2, "cambio": {
        "tipo": "mover", "paralelo": "AAA1001-01", "bloqueDesde": 0, "destino": 2, "salaDestino": 14}})))
    respuestas.append(_ok(c.get(url)))
    respuestas.append(_ok(c.post(f"{url}/deshacer", json={"version": 3})))
    respuestas.append(_ok(c.post(f"{url}/fotografia", json={"version": 4})))
    respuestas.append(_ok(c.get(url)))
    for r in respuestas:
        assert r["profesoresSinSigla"] == [{"nombre": "Zoe Nueva", "tipo": "PLANTA"}]
        assert list(r)[list(r).index("bloquesProtegidos") + 1] == "profesoresSinSigla"
    assert {tuple(r) for r in respuestas} == {tuple(respuestas[1])}  # las mismas claves, en el mismo orden


def test_configuracion_igual_en_patch_y_get(c) -> None:
    url = crear_b(c)
    for v, cuerpo in ((1, {"horasPorBloque": 1.5}), (2, {"quitarHorasPorBloque": True})):
        r = _ok(c.patch(f"{url}/configuracion", json={"version": v, **cuerpo}))
        assert r["configuracion"] == _ok(c.get(url))["configuracion"]


def test_error_igual_en_get_y_post(c, url_r3) -> None:
    """El 422 de validación tiene la misma forma en un GET (consulta) y en un POST (cuerpo)."""
    get = c.get(f"{url_r3}/salas-libres", params={"bloque": 35})
    post = c.post(f"{url_r3}/simular", json={"paralelo": "CCC3003-01", "bloqueDesde": 1, "destino": 35})
    assert list(get.json()) == list(post.json()) == ["detail", "codigo", "mensaje"]
    assert _mal_formado(get) == "Pedido mal formado: bloque tiene que ser como máximo 34."
    assert _mal_formado(post) == "Pedido mal formado: destino tiene que ser como máximo 34."


# --- Revisión independiente de la 13h ---


def test_revision_el_mensaje_no_repite_una_clave_enorme(c) -> None:
    """Una clave que no se acepta se nombra solo si parece un nombre de campo: una enorme, con espacios o
    con un sustituto suelto no vuelve en el mensaje. Una clave «query» no se confunde con la ubicación."""
    url = crear_b(c)
    for clave in ("Z" * 100_000, "a b", "x" * 65):
        r = c.patch(f"{url}/configuracion", json={"version": 1, clave: 1})
        assert _mal_formado(r) == "Pedido mal formado: un campo no se acepta en este pedido."
    cambio = {"tipo": "mover", "paralelo": "AAA1001-01", "bloqueDesde": 0, "destino": 2, "Z" * 100_000: 1}
    assert len(_mal_formado(c.post(f"{url}/cambios", json={"version": 1, "cambio": cambio}))) < 100
    assert _mal_formado(c.patch(f"{url}/configuracion", json={"version": 1, "query": 1})).endswith(
        "query no se acepta en este pedido.")


def test_revision_un_error_propio_nombra_el_campo(c) -> None:
    """``_no_bool`` (``true`` donde va un entero) dice en qué campo; el del modelo entero, no."""
    url = crear_b(c)
    r = c.post(f"{url}/simular", json={"paralelo": "CCC3003-01", "bloqueDesde": True, "destino": 1})
    assert _mal_formado(r) == "Pedido mal formado: bloqueDesde: debe ser un número entero."
    assert _mal_formado(c.patch(f"{url}/configuracion", json={"version": 1})).endswith(
        ": Indica usarBusquedaLocal, horasPorBloque o quitarHorasPorBloque.")


def test_revision_quitar_horas_con_busqueda_local(c, url_r3) -> None:
    """Quitar las horas y cambiar ``usarBusquedaLocal`` a la vez: una sola versión, la fotografía se
    regenera, y deshacer la regeneración no devuelve las horas (no se deshacen, SPEC pedido 5)."""
    antes = _ok(c.get(url_r3))
    v, otro = antes["version"], not antes["configuracion"]["usarBusquedaLocal"]
    v = _ok(c.patch(f"{url_r3}/configuracion", json={"version": v, "horasPorBloque": 1.5}))["version"]
    r = _ok(c.patch(f"{url_r3}/configuracion", json={"version": v, "quitarHorasPorBloque": True,
                                                       "usarBusquedaLocal": otro}))
    assert r["version"] == v + 1 and "horasPorBloque" not in r["configuracion"]
    assert r["configuracion"]["usarBusquedaLocal"] is otro and r["edicion"]["porDeshacer"] == 1
    d = _ok(c.post(f"{url_r3}/deshacer", json={"version": v + 1}))
    assert "horasPorBloque" not in _ok(c.get(url_r3))["configuracion"] and d["version"] == v + 2
