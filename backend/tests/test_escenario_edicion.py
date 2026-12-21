"""Editar un escenario por HTTP: cambios, deshacer y regenerar (Sesión 13c, specs/escenario-edicion)."""

from __future__ import annotations

import json

import pytest

from apoyo_escenario import alterar, cliente, crear_b, importar, leer_b, planilla_b, predecir
from motor.cambios import validar_agregar
from motor.catalogo import construir_catalogo

MOVER = {"tipo": "mover", "paralelo": "CCC3003-01", "bloqueDesde": 1, "destino": 14, "salaDestino": 14}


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


def _ver(c, u):
    return _ok(c.get(u))


def _pedir(c, u, cambio):
    return c.post(f"{u}/cambios", json={"version": _ver(c, u)["version"], "cambio": cambio})


def _cambiar(c, u, cambio):
    return _ok(_pedir(c, u, cambio))


def _deshacer(c, u):
    return _ok(c.post(f"{u}/deshacer", json={"version": _ver(c, u)["version"]}))


def _guardado(carpeta, u):
    return json.loads((carpeta / (u.rsplit("/", 1)[1] + ".json")).read_text(encoding="utf-8"))


def _estado(carpeta, u):
    """Lo que deshacer tiene que devolver: grilla, fotografía (con su fecha y origen), configuración y pendientes."""
    d = _guardado(carpeta, u)
    edicion = d["edicion"] or {"horarios": d["importacion"]["datos"]["horarios"], "pendientes": [], "pila": []}
    return {"fotografia": d["fotografia"], "configuracion": d["configuracion"], **edicion}


def _sin_vacias_al_final(estado):
    """``deshacer`` alarga con ``None`` una fila más corta que la sala ([OBS], ``motor.cambios.deshacer``)."""
    filas = [list(f) for f in estado["horarios"]]
    for f in filas:
        while f and f[-1] in (None, ""):
            f.pop()
    return {**estado, "horarios": filas}


def _escenario(c, cambios, **hojas):
    """El escenario B con celdas cambiadas, ``{(fila, columna): [valores]}``, y con su predicción."""
    h = leer_b("horario.json")
    for (f, col), valores in cambios.items():
        h[f][col:col + len(valores)] = valores
    u = "/escenarios/" + importar(c, planilla_b(HorariosYSalas=h, **hojas)).json()["escenarioId"]
    assert predecir(c, u, 1).status_code == 200
    return u


TALLER = {(11, 13): ["AAA1001-2", "TALLER", "BETO, DANI", "S3", 20], (3, 5): ["BETO, DANI"], (17, 5): ["BETO, DANI"]}
RESERVA = {(20, 3): ["RESERVADO DECANATO"]}
CADENA = [
    MOVER,
    {"tipo": "sala", "paralelo": "AAA1001-01", "bloque": 14, "columna": 3, "salaDestino": 9},
    {"tipo": "agregar", "paralelo": "DDD4004-1", "actividad": "AYUDANTIA", "destino": 20, "salaDestino": 4},
    {"tipo": "agregar", "paralelo": "EEE5005-1", "actividad": "CATEDRA", "destino": 21, "salaDestino": 9},
    {"tipo": "actividad", "paralelo": "BBB2002-01", "bloque": 23, "columna": 8, "actividad": "TALLER"},
    {"tipo": "a3", "paralelo": "BBB2002-01", "bloque": 0, "columna": 8},
    {"tipo": "eliminar", "paralelo": "DDD4004-01", "bloque": 16, "columna": 8},
    {"tipo": "intercambio", "bloque": 1, "a": {"paralelo": "AAA1001-02", "columna": 3},
     "b": {"paralelo": "BBB2002-02", "columna": 8}},
    {"tipo": "profesores", "paralelo": "AAA1001-02"},
    {"tipo": "eliminarVarios", "reservas": ["RESERVADO DECANATO"]},
    {"tipo": "disponibilidad", "sigla": "E", "bloque": 16},
]


# --- Criterio 1: todos los tipos, y deshacer ---


def test_un_cambio_de_cada_tipo_y_deshacer_todo_con_reinicios(c, tmp_path) -> None:
    u = _escenario(c, {**TALLER, **RESERVA})
    estados = [_estado(tmp_path, u)]
    for k, cambio in enumerate(CADENA, 1):
        antes = _ver(c, u)
        v = _cambiar(c, u, cambio)
        assert v == _ver(c, u) and v["version"] == antes["version"] + 1
        assert v["edicion"]["porDeshacer"] == k
        assert len(v["edicion"]["pendientes"]) > len(antes["edicion"]["pendientes"])
        assert all(p["texto"] and p["fecha"] for p in v["edicion"]["pendientes"])
        assert _ok(c.get(f"{u}/vigencia"))["alDia"], cambio
        estados.append(_estado(tmp_path, u))
        assert estados[-1]["horarios"] != estados[-2]["horarios"], cambio
        if k % 4 == 0:
            c = cliente(tmp_path)
    assert {x["tipo"] for x in CADENA} == {"mover", "sala", "agregar", "actividad", "a3", "eliminar", "intercambio",
                                           "profesores", "eliminarVarios", "disponibilidad"}
    c = cliente(tmp_path)
    for esperado in reversed(estados[:-1]):
        _deshacer(c, u)
        assert _sin_vacias_al_final(_estado(tmp_path, u)) == _sin_vacias_al_final(esperado)
    r = c.post(f"{u}/deshacer", json={"version": _ver(c, u)["version"]})
    assert (r.status_code, r.json()["codigo"]) == (409, "nada_que_deshacer")


def test_las_celdas_de_cada_cambio(c, tmp_path) -> None:
    u = _escenario(c, {**TALLER, **RESERVA})
    for cambio in CADENA:
        _cambiar(c, u, cambio)
    g = _estado(tmp_path, u)["horarios"]
    assert g[3][13:16] == [""] * 3 and g[16][13:15] == ["CCC3003-1", "CATEDRA"]
    assert (g[16][3], g[16][8]) == ("", "AAA1001-1")
    assert g[22][3:5] == ["DDD4004-1", "AYUDANTIA"] and g[23][8:10] == ["EEE5005-1", "CATEDRA"]
    assert g[25][9] == "TALLER" and "A3" in g[2][11] and g[18][8:11] == [""] * 3
    assert (g[3][3], g[3][8]) == ("BBB2002-2", "AAA1001-2")
    assert g[3][10] == g[17][5] == g[11][15] == "DANI, BETO"  # cátedra y taller invertidos
    assert g[20][3] == "" and "E" in (g[18][18] + g[18][19])
    assert _guardado(tmp_path, u)["importacion"]["datos"]["horarios"][3][13] == "CCC3003-1"  # la importada, intacta


# --- Criterio 2: mover es lo que dijo /simular y lo que da la planilla ya movida ---


def _cifras(v):
    return v["fotografia"]["resumen"]


def test_mover_es_simular_y_es_importar_la_planilla_movida(c, url, tmp_path) -> None:
    sim = _ok(c.post(f"{url}/simular", json={k: v for k, v in MOVER.items() if k != "tipo"}))
    v = _cambiar(c, url, MOVER)
    comunes = sim["despues"].keys() & _cifras(v).keys()
    assert comunes and {k: sim["despues"][k] for k in comunes} == {k: _cifras(v)[k] for k in comunes}
    assert v["edicion"]["pendientes"][-1]["verificado"] == (
        sim["despues"]["alumnosConChoque"] - sim["antes"]["alumnosConChoque"])

    otra = "/escenarios/" + importar(c, planilla_b(HorariosYSalas=_estado(tmp_path, url)["horarios"])).json()["escenarioId"]
    _ok(predecir(c, otra, 1))
    assert _cifras(_ver(c, otra)) == _cifras(v)
    assert _guardado(tmp_path, otra)["fotografia"]["alumnos"] == _guardado(tmp_path, url)["fotografia"]["alumnos"]
    for ruta, cuerpo in (("choques", {}), ("sugerencias", {"paralelo": "CCC3003-01", "bloqueDesde": 14})):
        a, b = (_ok(c.post(f"{x}/{ruta}", json=cuerpo)) for x in (url, otra))
        for x in (a, b):
            x.pop("escenarioId"), x.pop("version")
        assert a == b


def test_las_consultas_usan_la_grilla_editada(c, url) -> None:
    libres = f"{url}/salas-libres?bloque=14"
    antes = {s["nombre"] for s in _ok(c.get(libres))["salas"]}
    _cambiar(c, url, MOVER)
    assert antes - {s["nombre"] for s in _ok(c.get(libres))["salas"]} == {"S3"}


# --- Criterio 3: un caso por código ---

LAB = {(18, 9): ["LABORATORIO"], (18, 13): ["DDD4004-1", "LABORATORIO", "BETO", "S3", 20], (25, 13): ["RESERVADO"]}


@pytest.mark.parametrize(("cambio", "codigo"), [
    ({**MOVER, "paralelo": "AAA1001-01", "bloqueDesde": 0, "destino": 16, "salaDestino": 4}, "ocupado"),
    ({**MOVER, "destino": 24}, "clave_protegida"),
    ({**MOVER, "destino": 1}, "movimiento_invalido"),
    ({**MOVER, "destino": 28}, "movimiento_invalido"),
    ({**MOVER, "destino": 14, "salaDestino": 4}, "movimiento_invalido"),
    ({**MOVER, "paralelo": "ZZZ9999-01"}, "paralelo_desconocido"),
    ({**MOVER, "bloqueDesde": 2}, "sin_clase_en_bloque"),
    ({**MOVER, "columna": 3}, "sin_clase_en_bloque"),
    ({"tipo": "sala", "paralelo": "AAA1001-01", "bloque": 0, "columna": 3, "salaDestino": 9}, "sala_no_disponible"),
    ({"tipo": "agregar", "paralelo": "DDD4004-1", "actividad": "CATEDRA", "destino": 0, "salaDestino": 4},
     "sala_no_disponible"),
    ({"tipo": "agregar", "paralelo": "DDD4004-1", "actividad": "CATEDRA", "destino": 2, "salaDestino": 5},
     "sala_no_disponible"),
    ({"tipo": "agregar", "paralelo": "FIN100-1401", "actividad": "CATEDRA", "destino": 2, "salaDestino": 4},
     "paralelo_invalido"),
    ({"tipo": "agregar", "paralelo": "RESERVADO 1", "actividad": "CATEDRA", "destino": 2, "salaDestino": 4},
     "paralelo_invalido"),
    ({"tipo": "agregar", "paralelo": "constructor-1", "actividad": "CATEDRA", "destino": 2, "salaDestino": 4},
     "paralelo_invalido"),
    ({"tipo": "agregar", "paralelo": "DDD4004-1", "actividad": "CATEDRA", "destino": 16, "salaDestino": 4},
     "movimiento_invalido"),
    ({"tipo": "intercambio", "bloque": 0, "a": {"paralelo": "AAA1001-01", "columna": 3},
      "b": {"paralelo": "AAA1001-01", "columna": 3}}, "no_intercambiable"),
    ({"tipo": "intercambio", "bloque": 0, "a": {"paralelo": "AAA1001-01", "columna": 3},
      "b": {"paralelo": "BBB2002-02", "columna": 8}}, "sin_clase_en_bloque"),
    ({"tipo": "profesores", "paralelo": "AAA1001-01"}, "no_se_puede_invertir"),
    ({"tipo": "eliminarVarios", "reservas": ["RESERVADO"]}, "grupo_desconocido"),
    ({"tipo": "eliminarVarios"}, "grupo_desconocido"),
    ({"tipo": "disponibilidad", "sigla": "Z", "bloque": 2}, "sigla_desconocida"),
])
def test_un_cambio_que_no_se_puede_da_su_codigo_y_no_cambia_nada(c, url, tmp_path, cambio, codigo) -> None:
    antes = _guardado(tmp_path, url)
    r = _pedir(c, url, cambio)
    assert (r.status_code, r.json().get("codigo")) == (422, codigo), r.text
    assert r.json()["mensaje"]
    assert _guardado(tmp_path, url) == antes


def test_laboratorio_en_dos_salas(c, tmp_path) -> None:
    """V-24: se mueve a las dos salas, o responde ``sin_sala_libre``."""
    u = _escenario(c, LAB)
    r = _pedir(c, u, {**MOVER, "paralelo": "DDD4004-01", "bloqueDesde": 16, "destino": 23, "salaDestino": 4})
    assert (r.status_code, r.json()["codigo"]) == (422, "sin_sala_libre")
    _cambiar(c, u, {**MOVER, "paralelo": "DDD4004-01", "bloqueDesde": 16, "destino": 20, "salaDestino": 14})
    g = _estado(tmp_path, u)["horarios"]
    assert [g[22][x] for x in (3, 8, 13)].count("DDD4004-1") == 2 and (g[18][8], g[18][13]) == ("", "")


CURSOS = [["Clave", "Asignatura", "Carrera", "Paralelo"], *[["", "", "", p] for p in (
    "AAA1001-1", "AAA1001-2", "BBB2002-1", "BBB2002-2", "DDD4004-1", "MAT1000-XX")]]


def test_una_clase_fuera_de_la_simulacion_no_se_mueve_ni_se_agrega(c) -> None:
    """Decisión 4: CCC3003-1 está en el horario, pero no en CursosYProfes."""
    u = _escenario(c, {}, CursosYProfes=CURSOS)
    assert _pedir(c, u, MOVER).json()["codigo"] == "paralelo_excluido"
    r = _pedir(c, u, {"tipo": "agregar", "paralelo": "CCC3003-1", "actividad": "CATEDRA", "destino": 2, "salaDestino": 4})
    assert r.json()["codigo"] == "paralelo_excluido"
    v = _cambiar(c, u, {"tipo": "eliminarVarios", "fuera": ["CCC3003-1"]})
    assert v["edicion"]["porDeshacer"] == 1


@pytest.mark.parametrize("cambio", [
    {**MOVER, "excepcion": True}, {**MOVER, "profesorSupuesto": "ANA"}, {**MOVER, "destino": 35},
    {k: v for k, v in MOVER.items() if k != "salaDestino"}, {"tipo": "otro"},
    {"tipo": "actividad", "paralelo": "AAA1001-01", "bloque": 0, "columna": 3, "actividad": "Lab"}])
def test_un_cambio_mal_escrito_es_un_422(c, url, cambio) -> None:
    r = _pedir(c, url, cambio)
    # Sesión 13h: el 422 de validación trae además su codigo propio, distinto de los del motor
    assert r.status_code == 422 and r.json()["codigo"] == "pedido_mal_formado" and r.json()["detail"]


# --- Criterio 4: versiones ---


def test_version_vieja_y_escenario_sin_fotografia(c, url, tmp_path) -> None:
    _cambiar(c, url, MOVER)
    antes = _guardado(tmp_path, url)
    for ruta, extra in (("cambios", {"cambio": MOVER}), ("deshacer", {}), ("fotografia", {})):
        r = c.post(f"{url}/{ruta}", json={"version": 2, **extra})
        assert (r.status_code, r.json()["codigo"]) == (409, "version_desactualizada"), ruta
    assert _guardado(tmp_path, url) == antes
    sin = crear_b(c)
    for ruta, extra in (("cambios", {"cambio": MOVER}), ("fotografia", {})):
        r = c.post(f"{sin}/{ruta}", json={"version": 1, **extra})
        assert (r.status_code, r.json()["codigo"]) == (409, "sin_fotografia"), ruta


# --- Criterio 5: cambia qué paralelos hay ---


def test_quitar_el_ultimo_bloque_deja_la_fotografia_al_dia(c, url, tmp_path) -> None:
    inicio = _estado(tmp_path, url)
    _cambiar(c, url, {"tipo": "eliminar", "paralelo": "DDD4004-01", "bloque": 16, "columna": 8})
    assert _ok(c.get(f"{url}/vigencia"))["alDia"]
    _ok(c.post(f"{url}/choques", json={}))
    _deshacer(c, url)
    assert _estado(tmp_path, url) == inicio
    assert _ok(c.get(f"{url}/vigencia"))["alDia"]


def test_una_fotografia_desactualizada_no_deja_mover(c, url, tmp_path) -> None:
    def vieja(d):
        d["fotografia"]["origen"]["paralelos"] = "otra"

    otra = alterar(tmp_path, url, vieja)
    r = _pedir(otra, url, MOVER)
    assert (r.status_code, r.json()["codigo"]) == (409, "fotografia_desactualizada")
    _ok(otra.post(f"{url}/fotografia", json={"version": 2}))
    _cambiar(otra, url, MOVER)


# --- Regenerar, configuración y predicción con cambios pendientes (criterio 6) ---


def test_regenerar_se_deshace_y_no_es_un_pendiente(c, url, tmp_path) -> None:
    _cambiar(c, url, MOVER)
    antes = _estado(tmp_path, url)
    v = _ok(c.post(f"{url}/fotografia", json={"version": 3, "usarBusquedaLocal": False}))
    assert (v["configuracion"]["usarBusquedaLocal"], v["fotografia"]["busquedaLocal"]) == (False, False)
    assert (len(v["edicion"]["pendientes"]), v["edicion"]["porDeshacer"]) == (len(antes["pendientes"]), 2)
    v = _deshacer(c, url)
    assert v["configuracion"]["usarBusquedaLocal"] is True and _estado(tmp_path, url) == antes


def test_la_configuracion_conserva_los_pendientes_y_se_deshace(c, url, tmp_path) -> None:
    _cambiar(c, url, MOVER)
    antes = _estado(tmp_path, url)
    v = _ok(c.patch(f"{url}/configuracion", json={"version": 3, "usarBusquedaLocal": False}))
    assert v["edicion"] == {"pendientes": antes["pendientes"], "porDeshacer": 2}
    _deshacer(c, url)
    assert _estado(tmp_path, url) == antes


def test_otra_prediccion_conserva_los_cambios_y_deshacer_reparte_de_nuevo(c, url, tmp_path) -> None:
    _cambiar(c, url, MOVER)
    _ok(c.post(f"{url}/fotografia", json={"version": 3}))
    _cambiar(c, url, {"tipo": "a3", "paralelo": "BBB2002-01", "bloque": 0, "columna": 8})
    v = _ok(predecir(c, url, 5, N_SIMULACIONES=3))
    v = _ver(c, url)
    assert v["fotografia"]["replicas"] == 3 and v["edicion"]["porDeshacer"] == 2  # sin la regeneración
    _deshacer(c, url)
    v = _deshacer(c, url)
    assert v["edicion"] == {"pendientes": [], "porDeshacer": 0}

    limpia = crear_b(c)
    _ok(predecir(c, limpia, 1, N_SIMULACIONES=3))
    a, b = _guardado(tmp_path, url), _guardado(tmp_path, limpia)
    assert a["fotografia"]["alumnos"] == b["fotografia"]["alumnos"]
    assert a["edicion"]["horarios"] == b["importacion"]["datos"]["horarios"]
    assert _cifras(v) == _cifras(_ver(c, limpia))


# --- Archivo guardado ---


def test_lee_un_archivo_del_formato_1(url, tmp_path) -> None:
    def viejo(d):
        d["formato"] = 1
        del d["edicion"], d["configuracion"]["reservasComoBloqueo"]

    otra = alterar(tmp_path, url, viejo)
    assert _ver(otra, url)["edicion"] == {"pendientes": [], "porDeshacer": 0}
    _cambiar(otra, url, MOVER)
    assert _guardado(tmp_path, url)["formato"] == 2


def test_la_pila_guarda_solo_lo_que_cambio_y_la_vista_no_trae_alumnos(c, url, tmp_path) -> None:
    v = _cambiar(c, url, {"tipo": "agregar", "paralelo": "EEE5005-1", "actividad": "CATEDRA", "destino": 21,
                          "salaDestino": 9})
    entrada = _guardado(tmp_path, url)["edicion"]["pila"][-1]
    assert "fotografia" not in entrada and "alumnos" not in entrada["fotoAntes"]
    assert [p["tipo"] for p in v["edicion"]["pendientes"]] == ["agregar", "foto"]
    for clave in ("codificada", "fotoAntes", "asignaciones", "101-2"):
        assert clave not in json.dumps(v)


def test_una_disponibilidad_que_ya_estaba_no_cambia_nada(c, url, tmp_path) -> None:
    antes = _guardado(tmp_path, url)
    assert _cambiar(c, url, {"tipo": "disponibilidad", "sigla": "a", "bloque": 2})["version"] == 2
    assert _guardado(tmp_path, url) == antes


# --- Lo que se ofrece para una clase, y el profesor supuesto ---


def test_opciones_de_una_clase(c, url) -> None:
    ruta = f"{url}/ediciones"
    r = _ok(c.get(ruta, params={"paralelo": "AAA1001-01", "bloque": 14, "columna": 3}))
    assert ([s["columna"] for s in r["salasMismoBloque"]], r["puedeInvertir"]) == ([14, 9], False)  # en el orden del motor
    r = c.get(ruta, params={"paralelo": "AAA1001-01", "bloque": 14, "columna": 8})
    assert (r.status_code, r.json()["codigo"]) == (422, "sin_clase_en_bloque")
    solo = _escenario(c, {(11, 13): ["AAA1001-2", "TALLER", "DANI", "S3", 20]})  # un profesor por clase: no hay qué invertir
    assert not _ok(c.get(f"{solo}/ediciones", params={"paralelo": "AAA1001-02", "bloque": 1, "columna": 3}))["puedeInvertir"]
    assert _pedir(c, solo, {"tipo": "profesores", "paralelo": "AAA1001-02"}).json()["codigo"] == "no_se_puede_invertir"
    con = _escenario(c, TALLER)
    assert _ok(c.get(f"{con}/ediciones", params={"paralelo": "AAA1001-02", "bloque": 1, "columna": 3}))["puedeInvertir"]


def test_simular_y_sugerencias_dicen_lo_mismo_con_un_profesor_supuesto(c) -> None:
    """Decisión 3: DDD4004-01 sin profesor, suponiendo que la hace BETO."""
    u = _escenario(c, {(18, 10): [""]})
    clase = {"paralelo": "DDD4004-01", "bloqueDesde": 16, "profesorSupuesto": "BETO"}
    s = {x["idHasta"]: x for x in _ok(c.post(f"{u}/sugerencias", json={**clase, "reubicar": False}))["sugerencias"]}
    assert s[15]["bloqueado"] and not s[14]["bloqueado"]
    for destino, x in s.items():
        r = c.post(f"{u}/simular", json={**clase, "destino": destino})
        if r.status_code == 200:
            assert (r.json()["bloqueado"], r.json()["motivo"]) == (x["bloqueado"], x["motivo"]), destino
    sin = _ok(c.post(f"{u}/simular", json={k: v for k, v in {**clase, "destino": 15}.items() if k != "profesorSupuesto"}))
    assert sin["bloqueado"] is False


# --- Reservas (decisión 5) y validar_agregar, en el motor ---


def test_las_reservas_no_son_clases_y_borrarlas_no_desactualiza(c) -> None:
    u = _escenario(c, RESERVA)
    v = _cambiar(c, u, {"tipo": "eliminarVarios", "reservas": ["RESERVADO DECANATO"]})
    assert v["edicion"]["pendientes"][-1]["texto"]
    assert _ok(c.get(f"{u}/vigencia"))["alDia"]


def test_catalogo_con_y_sin_reservas_como_bloqueo() -> None:
    h = leer_b("horario.json")
    h[20][3] = "reservado-1"
    antes, con = construir_catalogo(h, {}), construir_catalogo(h, {"reservasComoBloqueo": True})
    assert len(antes["entradas"]) == len(con["entradas"]) + 1 and antes["excluidas"] == []
    assert [(x["texto"], x["motivo"], x["bloque"]) for x in con["excluidas"]] == [("reservado-1", "asignatura", 18)]


def test_validar_agregar_dice_si_el_paralelo_ya_tenia_clases() -> None:
    h = leer_b("horario.json")
    p = {"paralelo": "DDD4004-1", "actividad": "taller", "destino": 2, "columnaDestino": 4}
    assert validar_agregar(h, {}, p) == {"texto": "DDD4004-1", "paralelo": "DDD4004-01", "actividad": "TALLER",
                                         "existente": True}
    assert validar_agregar(h, {}, {**p, "paralelo": "NUE1000-1"})["existente"] is False
    assert validar_agregar(h, {}, {**p, "actividad": "x"})["codigo"] == "movimiento_invalido"
