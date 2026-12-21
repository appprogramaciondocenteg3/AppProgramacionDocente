"""Profesores en la API (Sesión 13f, V-10 y V-19): leer, corregir, deshacer, el bloqueo, la carga y la
importación con la hoja «ProfesoresPorActividad» y sin ella. Datos inventados del escenario B.

specs/escenario-profesores/SPEC.md, «Criterios de aceptación».
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from apoyo_escenario import cliente, crear_b, importar, leer_b, planilla_b, predecir
from app.escenarios.profesores import tabla_antes, volver_tabla

HOJA = [["Paralelo", "Actividad", "Profesor"], ["AAA1001-1", "CATEDRA", "ZOE"], ["AAA1001-1", "TALLER", "ANA"],
        ["XYZ9999-1", "CATEDRA", "X"]]


def _b_predicho(tmp_path: Path) -> tuple[TestClient, str]:
    c = cliente(tmp_path)
    url = crear_b(c)
    assert predecir(c, url, 1).status_code == 200
    return c, url


def _de(actividades: list[dict[str, Any]], paralelo: str, actividad: str = "CATEDRA") -> dict[str, Any]:
    return next(x for x in actividades if x["paralelo"] == paralelo and x["actividad"] == actividad)


def _fila(carga: list[dict[str, Any]], profesor: str) -> dict[str, Any]:
    return next(f for f in carga if f["profesor"] == profesor)


def _corregir(c: TestClient, url: str, version: int, paralelo: str, profesores: list[str],
              actividad: str = "CATEDRA") -> Any:
    return c.post(f"{url}/cambios", json={"version": version, "cambio": {
        "tipo": "profesor", "paralelo": paralelo, "actividad": actividad, "profesores": profesores}})


# --- Leer ---


def test_sin_hoja_todo_deducido(tmp_path: Path) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    r = c.get(f"{url}/profesores")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["version"] == 1 and d["dudosos"] == []
    assert _de(d["actividades"], "AAA1001-01") == {"paralelo": "AAA1001-01", "actividad": "CATEDRA",
                                                   "profesores": ["ANA"], "origen": "deducida"}
    assert {x["origen"] for x in d["actividades"]} == {"deducida"}
    # MAT1000-XX no tiene profesor en la celda: sale con la lista vacía.
    assert _de(d["actividades"], "MAT1000-XX")["profesores"] == []


def test_carga_sin_horas_por_bloque_y_con_ellas(tmp_path: Path) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    d = c.get(f"{url}/profesores/carga").json()
    assert d["horasPorBloque"] is None
    ana = _fila(d["carga"], "ANA")
    assert ana == {"profesor": "ANA", "sigla": "A", "tipo": "PLANTA", "catedra": 3, "taller": 0, "laboratorio": 0,
                   "bloques": 3, "horas": None, "paralelos": ["AAA1001-01", "DDD4004-01"]}
    assert _fila(d["carga"], "EVA")["tipo"] == "AGREGADO"
    assert [f["profesor"] for f in d["carga"]] == ["ANA", "BETO", "CARLA", "DANI", "EVA"]

    r = c.patch(f"{url}/configuracion", json={"version": 1, "horasPorBloque": 1.5})
    assert r.status_code == 200, r.text
    assert r.json()["configuracion"]["horasPorBloque"] == 1.5 and r.json()["version"] == 2
    d = c.get(f"{url}/profesores/carga").json()
    assert d["horasPorBloque"] == 1.5 and _fila(d["carga"], "ANA")["horas"] == 4.5
    # El mismo valor no cambia nada.
    assert c.patch(f"{url}/configuracion", json={"version": 2, "horasPorBloque": 1.5}).json()["version"] == 2


def test_horas_por_bloque_no_pide_regenerar(tmp_path: Path) -> None:
    c, url = _b_predicho(tmp_path)
    r = c.patch(f"{url}/configuracion", json={"version": 2, "horasPorBloque": 2})
    assert r.status_code == 200, r.text
    assert r.json()["edicion"]["porDeshacer"] == 0
    assert c.get(f"{url}/vigencia").json()["alDia"] is True


def test_horas_por_bloque_invalidas(tmp_path: Path) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    for cuerpo in ({"version": 1, "horasPorBloque": 0}, {"version": 1, "horasPorBloque": -2},
                   {"version": 1, "horasPorBloque": "2"}, {"version": 1, "horasPorBloque": True}, {"version": 1}):
        assert c.patch(f"{url}/configuracion", json=cuerpo).status_code == 422, cuerpo
    infinito = c.patch(f"{url}/configuracion", content='{"version": 1, "horasPorBloque": Infinity}',
                       headers={"content-type": "application/json"})
    assert infinito.status_code == 422
    assert c.get(url).json()["version"] == 1


# --- Corregir y deshacer ---


def test_corregir_deshacer_y_reabrir(tmp_path: Path) -> None:
    c, url = _b_predicho(tmp_path)
    r = _corregir(c, url, 2, "AAA1001-01", ["ANA", " EVA "])
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["version"] == 3 and v["edicion"]["porDeshacer"] == 1
    cambio = v["edicion"]["pendientes"][-1]
    assert {k: cambio[k] for k in ("tipo", "paralelo", "actividad", "profesores", "antes", "origenAntes")} == {
        "tipo": "profesor", "paralelo": "AAA1001-01", "actividad": "CATEDRA", "profesores": ["ANA", "EVA"],
        "antes": ["ANA"], "origenAntes": "deducida"}
    entradas = [e for e in v["catalogo"]["entradas"] if e["paralelo"] == "AAA1001-01"]
    assert entradas and all(e["profesores"] == ["ANA", "EVA"] for e in entradas)
    assert _de(c.get(f"{url}/profesores").json()["actividades"], "AAA1001-01") == {
        "paralelo": "AAA1001-01", "actividad": "CATEDRA", "profesores": ["ANA", "EVA"], "origen": "editada"}
    eva = _fila(c.get(f"{url}/profesores/carga").json()["carga"], "EVA")
    assert eva["catedra"] == 4 and eva["paralelos"] == ["AAA1001-01", "CCC3003-01"]

    # Persiste: otra aplicación sobre la misma carpeta lo lee igual.
    otro = cliente(tmp_path)
    assert _de(otro.get(f"{url}/profesores").json()["actividades"], "AAA1001-01")["origen"] == "editada"
    # La pila guarda solo la celda que cambió.
    guardado = (tmp_path / (url.rsplit("/", 1)[1] + ".json")).read_text(encoding="utf-8")
    assert '"tablaAntes":{"sinTabla":true,"celdas":[["AAA1001-01","CATEDRA",null]]}' in guardado

    r = otro.post(f"{url}/deshacer", json={"version": 3})
    assert r.status_code == 200, r.text
    assert r.json()["edicion"] == {"pendientes": [], "porDeshacer": 0}
    assert _de(otro.get(f"{url}/profesores").json()["actividades"], "AAA1001-01") == {
        "paralelo": "AAA1001-01", "actividad": "CATEDRA", "profesores": ["ANA"], "origen": "deducida"}
    assert _fila(otro.get(f"{url}/profesores/carga").json()["carga"], "EVA")["catedra"] == 2


def test_el_mismo_profesor_no_cambia_nada(tmp_path: Path) -> None:
    c, url = _b_predicho(tmp_path)
    r = _corregir(c, url, 2, "AAA1001-01", [" ANA "])
    assert r.status_code == 200 and r.json()["version"] == 2


def test_bloqueo_por_dos_clases_a_la_vez(tmp_path: Path) -> None:
    c, url = _b_predicho(tmp_path)
    r = _corregir(c, url, 2, "CCC3003-01", ["BETO"])
    assert r.status_code == 422, r.text
    d = r.json()
    assert (d["codigo"], d["profesor"], d["bloque"], d["paralelos"]) == ("ocupado", "BETO", 1, ["AAA1001-02"])
    assert "dos clases a la vez" in d["mensaje"]
    assert c.get(url).json()["version"] == 2


def test_mover_usa_el_profesor_corregido(tmp_path: Path) -> None:
    """DDD4004-01 (Mi 5-6) a Vi 1-2, donde EVA hace CCC3003-01: con ANA se puede; con EVA, no (V-07)."""
    c, url = _b_predicho(tmp_path)
    mover = {"tipo": "mover", "paralelo": "DDD4004-01", "bloqueDesde": 16, "destino": 28, "salaDestino": 4}
    sim = c.post(f"{url}/simular", json={"paralelo": "DDD4004-01", "bloqueDesde": 16, "destino": 28})
    assert sim.status_code == 200, sim.text
    assert _corregir(c, url, 2, "DDD4004-01", ["EVA"]).status_code == 200
    r = c.post(f"{url}/cambios", json={"version": 3, "cambio": mover})
    assert r.status_code == 422, r.text
    assert r.json()["codigo"] == "ocupado" and "EVA" in r.json()["mensaje"]
    # Deshecha la corrección, el mismo movimiento pasa.
    assert c.post(f"{url}/deshacer", json={"version": 3}).status_code == 200
    r = c.post(f"{url}/cambios", json={"version": 4, "cambio": mover})
    assert r.status_code == 200, r.text


def test_otro_cambio_despues_conserva_la_tabla(tmp_path: Path) -> None:
    c, url = _b_predicho(tmp_path)
    assert _corregir(c, url, 2, "AAA1001-01", ["EVA"]).status_code == 200
    r = c.post(f"{url}/cambios", json={"version": 3, "cambio": {
        "tipo": "a3", "paralelo": "BBB2002-01", "bloque": 0, "columna": 8}})
    assert r.status_code == 200, r.text
    assert _de(c.get(f"{url}/profesores").json()["actividades"], "AAA1001-01")["profesores"] == ["EVA"]
    assert c.post(f"{url}/deshacer", json={"version": 4}).status_code == 200  # deshace el A3
    assert _de(c.get(f"{url}/profesores").json()["actividades"], "AAA1001-01")["profesores"] == ["EVA"]


def test_la_tabla_sigue_tras_regenerar_y_predecir(tmp_path: Path) -> None:
    """Revisión: regenerar (con ``horasPorBloque`` en el mismo PATCH) y otra predicción conservan la
    corrección, y después se sigue pudiendo deshacer."""
    c, url = _b_predicho(tmp_path)
    assert _corregir(c, url, 2, "AAA1001-01", ["EVA"]).status_code == 200
    usar = not c.get(url).json()["configuracion"]["usarBusquedaLocal"]
    r = c.patch(f"{url}/configuracion", json={"version": 3, "usarBusquedaLocal": usar, "horasPorBloque": 2})
    assert r.status_code == 200, r.text
    assert r.json()["configuracion"]["horasPorBloque"] == 2 and r.json()["edicion"]["porDeshacer"] == 2
    assert _de(c.get(f"{url}/profesores").json()["actividades"], "AAA1001-01")["profesores"] == ["EVA"]
    assert predecir(c, url, 4).status_code == 200  # la regeneración sale de la pila; la corrección no
    assert _de(c.get(f"{url}/profesores").json()["actividades"], "AAA1001-01")["origen"] == "editada"
    r = c.post(f"{url}/deshacer", json={"version": 5})
    assert r.status_code == 200, r.text
    assert r.json()["edicion"] == {"pendientes": [], "porDeshacer": 0}
    assert _de(c.get(f"{url}/profesores").json()["actividades"], "AAA1001-01")["origen"] == "deducida"
    assert c.get(f"{url}/profesores/carga").json()["horasPorBloque"] == 2


def test_errores_al_corregir(tmp_path: Path) -> None:
    c, url = _b_predicho(tmp_path)
    casos = [("AAA1001-01", ["ANA"], "AYUDANTIA", "profesor_invalido"),
             ("AAA1001-01", ["ANA, EVA"], "CATEDRA", "profesor_invalido"),
             ("AAA1001-01", ["ANA"], "TALLER", "profesor_invalido"),
             ("ZZZ0000-01", ["ANA"], "CATEDRA", "paralelo_desconocido")]
    for paralelo, nombres, actividad, codigo in casos:
        r = _corregir(c, url, 2, paralelo, nombres, actividad)
        assert (r.status_code, r.json()["codigo"]) == (422, codigo), r.text
    assert _corregir(c, url, 2, "AAA1001-01", ["ANA"], "OTRA").status_code == 422
    assert c.get(url).json()["version"] == 2


def test_corregir_sin_fotografia(tmp_path: Path) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    r = _corregir(c, url, 1, "AAA1001-01", ["EVA"])
    assert (r.status_code, r.json()["codigo"]) == (409, "sin_fotografia")


# --- Importación ---


def test_importar_con_la_hoja(tmp_path: Path) -> None:
    c = cliente(tmp_path)
    r = importar(c, planilla_b(ProfesoresPorActividad=HOJA))
    assert r.status_code == 201, r.text
    v = r.json()
    url = f"/escenarios/{v['escenarioId']}"
    act = c.get(f"{url}/profesores").json()
    assert _de(act["actividades"], "AAA1001-01") == {"paralelo": "AAA1001-01", "actividad": "CATEDRA",
                                                     "profesores": ["ZOE"], "origen": "hoja"}
    assert _de(act["actividades"], "AAA1001-01", "TALLER")["origen"] == "hoja"
    avisos = [(a["codigo"], a["hoja"], a["celda"], a["texto"]) for a in v["informe"]["avisos"]]
    assert ("paralelo_sin_clases", "ProfesoresPorActividad", "A4", "XYZ9999-01") in avisos
    assert ("tabla_sin_clases", "ProfesoresPorActividad", "A3", "AAA1001-01") in avisos
    assert not any(a[0] == "tabla_sin_clases" and a[3] == "XYZ9999-01" for a in avisos)
    # La carga y las entradas usan la hoja: ZOE hace AAA1001-01 y ANA solo DDD4004-01.
    carga = c.get(f"{url}/profesores/carga").json()["carga"]
    assert _fila(carga, "ZOE")["sigla"] == "" and _fila(carga, "ANA")["paralelos"] == ["DDD4004-01"]
    # Corregir sobre la hoja y deshacer devuelve el origen «hoja».
    assert predecir(c, url, 1).status_code == 200
    assert _corregir(c, url, 2, "AAA1001-01", ["ANA"]).status_code == 200
    assert c.post(f"{url}/deshacer", json={"version": 3}).status_code == 200
    assert _de(c.get(f"{url}/profesores").json()["actividades"], "AAA1001-01")["origen"] == "hoja"


def test_importar_sin_la_hoja_no_hay_avisos_de_profesores(tmp_path: Path) -> None:
    c = cliente(tmp_path)
    r = importar(c, planilla_b())
    assert r.status_code == 201, r.text
    codigos = {a["codigo"] for a in r.json()["informe"]["avisos"]}
    assert not codigos & {"mas_de_dos_nombres", "varios_sin_taller", "textos_distintos", "tabla_sin_clases"}


def test_importar_con_tres_nombres_en_una_celda(tmp_path: Path) -> None:
    horario = copy.deepcopy(leer_b("horario.json"))
    horario[2][5] = "ANA, BETO, CARLA"  # AAA1001-1 en Lu 1-2 (celda F3)
    c = cliente(tmp_path)
    r = importar(c, planilla_b(HorariosYSalas=horario))
    assert r.status_code == 201, r.text
    avisos = [a for a in r.json()["informe"]["avisos"] if a["codigo"] == "mas_de_dos_nombres"]
    assert [(a["nivel"], a["hoja"], a["celda"], a["texto"]) for a in avisos] == [
        ("advertencia", "HorariosYSalas", "D3", "AAA1001-01")]
    url = f"/escenarios/{r.json()['escenarioId']}"
    dudosos = c.get(f"{url}/profesores").json()["dudosos"]
    assert {(d["codigo"], d["paralelo"]) for d in dudosos} == {("mas_de_dos_nombres", "AAA1001-01"),
                                                               ("textos_distintos", "AAA1001-01")}


# --- La diferencia de la tabla en la pila ---


def test_tabla_antes_y_volver() -> None:
    hoja = {"A-01": {"CATEDRA": {"profesores": ["X"], "origen": "hoja"}}}
    for antes, despues in [
        (None, {"B-01": {"TALLER": {"profesores": ["Y"], "origen": "editada"}}}),
        (hoja, {"A-01": {"CATEDRA": {"profesores": ["Z"], "origen": "editada"}}}),
        (hoja, {**hoja, "B-01": {"CATEDRA": {"profesores": [], "origen": "editada"}}}),
        (hoja, {"A-01": {**hoja["A-01"], "TALLER": {"profesores": ["W"], "origen": "editada"}}}),
    ]:
        guardada = tabla_antes(antes, despues)
        assert volver_tabla(guardada, despues) == antes
        assert list((volver_tabla(guardada, despues) or {}).items()) == list((antes or {}).items())


def test_un_sustituto_suelto_no_llega_a_guardarse(tmp_path: Path) -> None:
    """Revisión de la 13c2, H4: un nombre con un sustituto UTF-16 suelto (cabe en JSON, no en UTF-8) se
    guardaba, la respuesta daba 500 y desde entonces el escenario también, tras reiniciar. Ahora es un 422,
    sin eco del valor, y el escenario no cambia. Lo mismo con los demás textos de ``/cambios``."""
    import json

    c, url = _b_predicho(tmp_path)
    archivo = tmp_path / (url.rsplit("/", 1)[1] + ".json")
    antes = archivo.read_bytes()
    cambios = [
        {"tipo": "profesor", "paralelo": "AAA1001-01", "actividad": "CATEDRA", "profesores": ["ANA", "\ud800EVA"]},
        {"tipo": "agregar", "paralelo": "CCC3003-01\udfff", "actividad": "CATEDRA", "destino": 2, "salaDestino": 4},
        {"tipo": "eliminarVarios", "fuera": ["\ud800"]}, {"tipo": "disponibilidad", "sigla": "\ud800", "bloque": 3}]
    for cambio in cambios:
        cuerpo = json.dumps({"version": 2, "cambio": cambio})  # json.dumps escribe «\ud800» escapado
        r = c.post(f"{url}/cambios", content=cuerpo, headers={"content-type": "application/json"})
        assert r.status_code == 422, cambio
        assert r.json()["codigo"] == "pedido_mal_formado" and "sustituto" in r.json()["mensaje"]
        assert "\ud800" not in r.text and "\\ud800" not in r.text
    assert archivo.read_bytes() == antes
    for otra in (c, cliente(tmp_path)):  # también tras reiniciar
        assert otra.get(url).status_code == 200 and otra.get(url).json()["version"] == 2
    assert _corregir(c, url, 2, "AAA1001-01", ["ANA", "😀EVA"]).status_code == 200  # un par completo sí vale
    assert _de(c.get(f"{url}/profesores").json()["actividades"], "AAA1001-01")["profesores"] == ["ANA", "😀EVA"]
