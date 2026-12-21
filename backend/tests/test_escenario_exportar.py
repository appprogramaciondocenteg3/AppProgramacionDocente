"""Exportar por HTTP (Sesión 13c2, A18; specs/escenario-exportar): cada archivo, abierto y comparado con la
grilla guardada, sobre el escenario B. Ningún archivo exportado se escribe en el repositorio: todo queda en
memoria y en ``tmp_path``."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from datetime import datetime

import pytest
from openpyxl import load_workbook

from apoyo_escenario import alterar, cliente, crear_b, importar, planilla_b, predecir
from app.escenarios.archivos import Tabla, csv_de, xlsx
from app.escenarios.exportar import HOJAS, TABLAS
from app.importacion.libro import referencia
from motor.catalogo import construir_catalogo, es_marca_a3, ocupacion_completa, texto
from motor.catalogo.grilla import celda
from motor.diagnosticos import info_salas
from motor.exportar import ocupacion_de_salas, semana_como_tabla
from motor.formato import redondear_js

MOVER = {"tipo": "mover", "paralelo": "CCC3003-01", "bloqueDesde": 1, "destino": 14, "salaDestino": 14}
CADENA = [
    MOVER,
    {"tipo": "sala", "paralelo": "AAA1001-01", "bloque": 0, "columna": 3, "salaDestino": 14},
    {"tipo": "a3", "paralelo": "BBB2002-01", "bloque": 0, "columna": 8},
    {"tipo": "eliminar", "paralelo": "DDD4004-01", "bloque": 16, "columna": 8},  # y se deshace
]
EXCEPCION = {"regla": "clave_protegida", "bloque": 24, "texto": "CLAVE PROTEGIDA", "autorizadoPor": "Dirección",
             "fecha": "2026-12-20", "motivo": "Única sala libre"}


def _ok(r):
    assert r.status_code == 200, r.text
    return r


def _version(c, u):
    return _ok(c.get(u)).json()["version"]


def _guardado(carpeta, u):
    return json.loads((carpeta / (u.rsplit("/", 1)[1] + ".json")).read_text(encoding="utf-8"))


def _exportar(c, u, tablas=TABLAS, **pedido):
    return c.post(f"{u}/exportar", json={"tablas": list(tablas), **pedido})


def _libro(contenido):
    """Cada hoja como lista de filas; una celda vacía es ``""``."""
    libro = load_workbook(io.BytesIO(contenido))
    return {h.title: [["" if v is None else v for v in f] for f in h.iter_rows(values_only=True)] for h in libro}


def _csv(contenido, separador=","):
    t = contenido.decode("utf-8")
    assert t.startswith("\ufeff")
    return list(csv.reader(io.StringIO(t[1:], newline=""), delimiter=separador))


def _recortar(filas):
    """Sin las celdas vacías del final de cada fila (el XLSX completa hasta el ancho de la hoja)."""
    salida = []
    for f in filas:
        f = list(f)
        while f and f[-1] in ("", None):
            f.pop()
        salida.append(f)
    return salida


@pytest.fixture
def editado(tmp_path):
    """El escenario B con su predicción y la cadena de cambios, con el último deshecho."""
    c = cliente(tmp_path)
    u = crear_b(c)
    _ok(predecir(c, u, 1))
    for cambio in CADENA:
        _ok(c.post(f"{u}/cambios", json={"version": _version(c, u), "cambio": cambio}))
    _ok(c.post(f"{u}/deshacer", json={"version": _version(c, u)}))
    return c, u


def test_celdas_comparadas_con_la_grilla(editado, tmp_path):
    c, u = editado
    hoja = _libro(_ok(_exportar(c, u)).content)["Celdas cambiadas"]
    d = _guardado(tmp_path, u)
    antes, ahora = d["importacion"]["datos"]["horarios"], d["edicion"]["horarios"]
    salas = info_salas(antes, construir_catalogo(antes, {}))
    # Recorrido propio de las dos grillas: Curso y Actividad de cada sala, una celda vacía igual a una que falta.
    esperadas = []
    for f in range(2, len(ahora)):
        for col in salas:
            a = [texto(celda(antes[f], col)), texto(celda(antes[f], col + 1))]
            b = [texto(celda(ahora[f], col)), texto(celda(ahora[f], col + 1))]
            if a != b:
                esperadas.append([referencia(f, col), texto(celda(antes[f], 0)), salas[col]["nombre"], *a, *b])
    assert hoja[0] == ["Celda", "Bloque", "Sala", "Curso antes", "Actividad antes", "Curso después",
                       "Actividad después"]
    assert hoja[1:] == esperadas
    # El mover (CCC3003-1 de Lu 3-4 a Mi 1-2, S3) y el cambio de sala (AAA1001-1 de S1 a S3); el eliminar se deshizo.
    assert {(x[0], x[3], x[5]) for x in esperadas} == {
        ("N4", "CCC3003-1", ""), ("N17", "", "CCC3003-1"), ("D3", "AAA1001-1", ""), ("N3", "", "AAA1001-1")}
    assert not any("DDD4004" in x[3] + x[5] for x in esperadas)


def test_marcas_a3_comparadas_con_la_grilla(editado, tmp_path):
    c, u = editado
    hoja = _libro(_ok(_exportar(c, u, ["marcasA3"])).content)["Marcas A3"]
    ahora = _guardado(tmp_path, u)["edicion"]["horarios"]
    assert hoja == [["Celda", "Bloque", "Sala", "Curso", "Marca A3", "Restaurar con"],
                    ["L3", "Lu 1 - 2", "S2", "BBB2002-1", "Poner", ""]]
    assert es_marca_a3(ahora[2][11]) and ahora[2][8] == "BBB2002-1"  # L3 es la Sala de S2, fila 3


def test_tablas_del_horario_comparadas_con_la_grilla(editado, tmp_path):
    c, u = editado
    libro = _libro(_ok(_exportar(c, u)).content)
    assert list(libro) == [HOJAS[t] for t in TABLAS]
    d = _guardado(tmp_path, u)
    antes, ahora = d["importacion"]["datos"]["horarios"], d["edicion"]["horarios"]
    cfg = {"modoNormalizacion": "v09", "siglasConGuion": ["FIN100-14"]}
    cat = construir_catalogo(ahora, cfg)
    salas = info_salas(antes, cat)
    ocupacion = ocupacion_de_salas(ahora, cat, salas, cfg)
    assert _recortar(libro["Ocupación de salas"]) == _recortar([ocupacion["encabezado"], *ocupacion["filas"]])
    por_bloque = {f[0]: f for f in libro["Ocupación de salas"][1:]}
    assert por_bloque["Mi 1 - 2"][3] == "CCC3003-01 cátedra" and "CCC3003" not in "".join(por_bloque["Lu 3 - 4"])
    assert por_bloque["Lu 1 - 2"][1:] == ["", "BBB2002-01 cátedra · A3", "AAA1001-01 cátedra"]
    semana = libro["Semana"]
    assert "CCC3003-01 cátedra · S3" in semana[1][3] and "CCC3003" not in semana[2][1]  # Mi 1-2 sí, Lu 3-4 no
    # Sin selección, todas las asignaturas: la semana es la del motor con todas marcadas.
    sel = {"asignaturas": dict.fromkeys(cat["asignaturas"], True)}
    t = semana_como_tabla(ahora, cat, None, salas, sel)
    assert [f[0] for f in semana] == [f[0] for f in [t["encabezado"], *t["filas"]]]
    horarios = libro["Horarios"]
    fila_ccc = next(f for f in horarios if f[0] == "CCC 3003-1")
    assert fila_ccc[3:5] == ["Miércoles 1-2", "Viernes 1-2"]
    assert [f[0] for f in horarios if f[0].startswith("Paralelos")] == [
        "Paralelos AAA 1001", "Paralelos BBB 2002", "Paralelos CCC 3003", "Paralelos DDD 4004", "Paralelos MAT 1000"]
    resumen = {f[0]: f for f in libro["ResumenHorarios"]}
    assert resumen["CCC3003-1"][1].split("\n")[0].startswith("Mi 1 - 2")
    assert resumen["BBB2002-1"][1].split("\n")[0] == "Lu 1 - 2 (S2/A3)"


def test_estimacion_profesores_y_configuracion(editado, tmp_path):
    c, u = editado
    libro = _libro(_ok(_exportar(c, u)).content)
    d = _guardado(tmp_path, u)
    cat = construir_catalogo(d["edicion"]["horarios"], {"modoNormalizacion": "v09", "siglasConGuion": ["FIN100-14"]})
    ocupacion = ocupacion_completa(cat, d["fotografia"]["alumnos"])
    r = d["prediccion"]["replicas"]
    assert libro["Estimación"][0] == ["Paralelo", "Estimación", "En CursosYProfes"]
    assert {f[0]: f[1] for f in libro["Estimación"][1:]} == {p: redondear_js(n / r) for p, n in ocupacion.items()}
    assert {f[2] for f in libro["Estimación"][1:]} == {"No"}  # el escenario B no trae CursosYProfes
    actividades = _ok(c.get(f"{u}/profesores")).json()["actividades"]
    assert libro["ProfesoresPorActividad"][1:] == [[a["paralelo"], a["actividad"], n, a["origen"]]
                                                   for a in actividades for n in a["profesores"] or [""]]
    config = dict(libro["Configuración"][1:])
    assert config["modoVentanas"] == "v23" and config["version"] == _version(c, u)
    assert libro["Excepciones"] == [["Cambio", "Fecha del cambio", "Regla", "Bloque", "Texto de la celda",
                                     "Autorizado por", "Fecha de la autorización", "Motivo"]]


def test_cada_csv_es_su_hoja(editado):
    c, u = editado
    libro = _libro(_ok(_exportar(c, u)).content)
    for t in TABLAS:
        for sep in (",", ";"):
            r = _ok(_exportar(c, u, [t], formato="csv", separador=sep))
            assert r.headers["content-type"].startswith("text/csv")
            assert f'filename="escenario-v{_version(c, u)}-{t}.csv"' in r.headers["content-disposition"]
            filas = _csv(r.content, sep)
            assert _recortar(filas) == _recortar([[str(v) for v in f] for f in libro[HOJAS[t]]]), t


def test_exportar_dos_veces_da_lo_mismo_y_no_cambia_el_escenario(editado, tmp_path):
    c, u = editado
    archivo = tmp_path / (u.rsplit("/", 1)[1] + ".json")
    antes, version = archivo.read_bytes(), _version(c, u)
    lista = _ok(c.get(f"{u}/exportar")).json()
    primero = _ok(_exportar(c, u)).content
    segundo = _ok(_exportar(c, u)).content
    assert primero == segundo
    assert _ok(_exportar(c, u, ["semana"], formato="csv")).content == _ok(_exportar(c, u, ["semana"], formato="csv")).content
    assert archivo.read_bytes() == antes and _version(c, u) == version
    assert lista["version"] == version and lista["cambios"] == {"celdas": 4, "marcasA3": 1, "excepciones": 0}
    assert _ok(c.get(u)).json()["edicion"]["porDeshacer"] == 3  # exportar no vacía los cambios aplicados
    # Otra aplicación sobre la misma carpeta (tras reiniciar) da el mismo archivo.
    assert _ok(_exportar(cliente(tmp_path), u)).content == primero


def test_excepciones_autorizadas(editado, tmp_path):
    _, u = editado

    def con_excepcion(d):
        d["edicion"]["pendientes"].append({"texto": "Mover DDD4004-01 a Ju 7 - 8", "fecha": "2026-12-21T10:00:00+00:00",
                                           "excepcion": EXCEPCION})

    c = alterar(tmp_path, u, con_excepcion)
    hoja = _libro(_ok(_exportar(c, u, ["excepciones"])).content)["Excepciones"]
    assert hoja[1:] == [["Mover DDD4004-01 a Ju 7 - 8", "2026-12-21T10:00:00+00:00", "clave_protegida", "Ju 7 - 8",
                         "CLAVE PROTEGIDA", "Dirección", "2026-12-20", "Única sala libre"]]
    assert _ok(c.get(f"{u}/exportar")).json()["cambios"]["excepciones"] == 1


def test_sin_prediccion_ni_ediciones(tmp_path):
    c = cliente(tmp_path)
    u = crear_b(c)
    lista = _ok(c.get(f"{u}/exportar")).json()
    estimacion = next(t for t in lista["tablas"] if t["tabla"] == "estimacion")
    assert not estimacion["disponible"] and "predicción" in estimacion["motivo"]
    assert all(t["disponible"] for t in lista["tablas"] if t["tabla"] != "estimacion")
    assert lista["cambios"] == {"celdas": 0, "marcasA3": 0, "excepciones": 0}
    r = _exportar(c, u, ["estimacion"])
    assert r.status_code == 409 and r.json()["codigo"] == "sin_fotografia"
    libro = _libro(_ok(_exportar(c, u, [t for t in TABLAS if t != "estimacion"])).content)
    assert len(libro["Celdas cambiadas"]) == 1 and len(libro["Marcas A3"]) == 1


def test_seleccion_y_columna_profesor(editado):
    c, u = editado
    hoja = _libro(_ok(_exportar(c, u, ["horarios"], seleccion={"profesores": ["EVA"]})).content)["Horarios"]
    assert hoja[0][-1] == "Profesor" and hoja[1][0] == "CCC 3003-1" and hoja[1][-1] == "EVA"  # H6
    assert len(hoja) == 2
    sin = _libro(_ok(_exportar(c, u, ["horarios"], seleccion={"profesores": ["EVA"], "campos": {"PROF": False}})
                     ).content)["Horarios"]
    assert "Profesor" not in sin[0]
    salas = _libro(_ok(_exportar(c, u, ["semana"], seleccion={"salas": ["A3"]})).content)["Semana"]
    assert salas[1][1] == "BBB2002-01 cátedra · S2/A3"
    una = _libro(_ok(_exportar(c, u, ["horarios"], seleccion={"asignaturas": ["AAA1001", "BBB2002"],
                                                              "campos": {"UNA": True}})).content)["Horarios"]
    assert una[0][0] == "Paralelo" and len(una) == 5


@pytest.mark.parametrize("pedido", [
    {"tablas": ["celdas", "semana"], "formato": "csv"}, {"tablas": ["otra"]}, {"tablas": []},
    {"tablas": ["celdas", "celdas"]}, {"tablas": ["semana"], "seleccion": {"salas": [0]}},
    {"tablas": ["semana"], "seleccion": {"campos": {"OTRO": True}}}, {"tablas": ["celdas"], "separador": "\t"},
    {"tablas": ["celdas"], "formato": "pdf"}])
def test_pedido_mal_formado(editado, pedido):
    c, u = editado
    r = c.post(f"{u}/exportar", json=pedido)
    assert r.status_code == 422 and r.json()["codigo"] == "pedido_mal_formado"


def test_escenario_inexistente(tmp_path):
    c = cliente(tmp_path)
    assert c.get(f"/escenarios/{'0' * 32}/exportar").status_code == 404
    assert c.post(f"/escenarios/{'0' * 32}/exportar", json={"tablas": ["celdas"]}).status_code == 404


def test_nada_se_vuelve_formula():
    t = Tabla("Uno", [["Curso", "Profesor"], ["=1+1", "+56 9"], ["@x", "normal"]])
    hoja = load_workbook(io.BytesIO(xlsx([t], datetime(2026, 12, 21))))["Uno"]
    assert hoja["A2"].value == "=1+1" and hoja["A2"].data_type == "s"
    assert _csv(csv_de(t)) == [["Curso", "Profesor"], ["'=1+1", "'+56 9"], ["'@x", "normal"]]


# --- Revisión independiente (2026-12-21): specs/escenario-exportar, «Revisión» ---


def test_estimacion_redondea_medio_hacia_arriba_y_sigue_cursosyprofes(tmp_path):
    """H2: con R = 1 (el escenario B) la estimación nunca tiene ½. Con R = 2, 5 / 2 da 3 (``Math.round``)
    y no 2 (``round`` de Python); los paralelos de CursosYProfes van primero y con «Sí». CCC3003-1 no
    está en CursosYProfes: no se simula ni sale en la tabla."""
    from test_escenario_edicion import CURSOS

    c = cliente(tmp_path)
    r = importar(c, planilla_b(CursosYProfes=CURSOS))
    u = f"/escenarios/{r.json()['escenarioId']}"
    _ok(predecir(c, u, 1, N_SIMULACIONES=2))
    d = _guardado(tmp_path, u)
    assert d["prediccion"]["replicas"] == 2
    cat = construir_catalogo(d["importacion"]["datos"]["horarios"], d["configuracion"] | {
        "paralelosCursos": d["importacion"]["datos"]["listas"]["paralelos"]})
    ocupacion = ocupacion_completa(cat, d["fotografia"]["alumnos"])
    assert any(n % 2 for n in ocupacion.values())  # hay al menos un ½ que redondear
    hoja = _libro(_ok(_exportar(c, u, ["estimacion"])).content)["Estimación"]
    # Math.round(n / 2) de un entero n ≥ 0 es (n + 1) // 2: sin pasar por redondear_js del motor.
    assert hoja[1:] == [[p, (ocupacion[p] + 1) // 2, "Sí"] for p in (
        "AAA1001-01", "AAA1001-02", "BBB2002-01", "BBB2002-02", "DDD4004-01", "MAT1000-XX")]


def test_textos_que_no_caben_en_un_xlsx():
    """H1: un sustituto UTF-16 suelto o U+FFFE daban un XLSX que no se abre (y el CSV, un 500); un texto
    de más de 32 767 caracteres, un libro «dañado» en Excel."""
    t = Tabla("Uno", [["Curso"], ["\ud800X"], ["A\ufffeB\uffff"], ["N\x00U\x1fL"], ["Z" * 40_000], ["=\ud800"]])
    hoja = load_workbook(io.BytesIO(xlsx([t], datetime(2026, 12, 21))))["Uno"]
    assert [hoja.cell(row=i, column=1).value for i in range(2, 5)] == ["X", "AB", "NUL"]
    assert len(hoja["A5"].value) == 32_767 and hoja["A6"].value == "=" and hoja["A6"].data_type == "s"
    assert _csv(csv_de(t))[1:] == [["\ufffdX"], ["A\ufffeB\uffff"], ["N\x00U\x1fL"], ["Z" * 40_000], ["'=\ufffd"]]


def test_un_profesor_con_un_caracter_que_xml_no_admite(editado):
    """H1 por HTTP: el nombre llega por ``/cambios`` (la API lo acepta) y la hoja se puede abrir."""
    c, u = editado
    cambio = {"tipo": "profesor", "paralelo": "AAA1001-01", "actividad": "CATEDRA", "profesores": ["EVA\ufffe"]}
    _ok(c.post(f"{u}/cambios", json={"version": _version(c, u), "cambio": cambio}))
    hoja = _libro(_ok(_exportar(c, u, ["profesores"])).content)["ProfesoresPorActividad"]
    assert ["AAA1001-01", "CATEDRA", "EVA", "editada"] in hoja
    assert ["AAA1001-01", "CATEDRA", "EVA\ufffe", "editada"] in _csv(_ok(_exportar(c, u, ["profesores"],
                                                                                    formato="csv")).content)


def test_el_zip_no_depende_del_sistema():
    """H3: ``ZipInfo`` marca el sistema que creó el archivo (0 en Windows, 3 en los demás): fijo, el mismo
    escenario da los mismos bytes en el servidor y en el computador del equipo."""
    contenido = xlsx([Tabla("Uno", [["a"]])], datetime(2026, 12, 21, 10, 30))
    with zipfile.ZipFile(io.BytesIO(contenido)) as z:
        assert {(i.create_system, i.date_time) for i in z.infolist()} == {(0, (1980, 1, 1, 0, 0, 0))}
        assert b"<dcterms:modified xsi:type=\"dcterms:W3CDTF\">2026-12-21T10:30:00Z<" in z.read("docProps/core.xml")
