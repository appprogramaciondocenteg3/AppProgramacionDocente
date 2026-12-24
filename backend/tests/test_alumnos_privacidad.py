"""Por dónde no pasa nunca el RUT ni el promedio (V-26; specs/alumnos-periodo/SPEC.md, sección 2): una prueba por lugar."""

from __future__ import annotations

import datetime as dt
import io
import json
import logging
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path

import pytest

from apoyo_alumnos import ENCABEZADOS, alumno, archivo, cargado, cargar, rut, rut_malo
from apoyo_escenario import carpeta_bd, cliente, importar, ingresar, predecir
from apoyo_historico import archivado, objetos, sql
from apoyo_importacion import RAIZ, planilla_minima
from app.escenarios import servicio
from app.historico import alumnos as modulo
from app.historico.claude import Respuesta
from app.importacion import importar_xlsx
from app.importacion.alumnos import importar_alumnos
from app.main import crear_app
from servidor_ia_simulada import SALAS, entorno

PROMEDIO = 6.4137  # no aparece por casualidad en otra parte
FILAS = (
    alumno(1, "AAA1001-1", "AAA1001", 0, PROMEDIO), alumno(2, "AAA1001-2", "AAA1001", 0, PROMEDIO),
    alumno(3, "", "AAA1001", 0, PROMEDIO), alumno(4, "", "AAA1001", 0, PROMEDIO), alumno(5, "", "AAA1001", 0, PROMEDIO),
    alumno("", "", "AAA1001"), alumno(rut_malo(6), "", "AAA1001"), alumno(rut(1, "suelto"), "", "AAA1001"),
    alumno(7, "", "AAA1001", rut(7)),  # las columnas corridas: un RUT donde iba un número
    alumno(8, rut(8), rut(8, "normal"), 0, rut(8), rut(8)),
    [*alumno(9, "", "AAA1001")[:5], dt.datetime(2026, 2, 1), PROMEDIO, 2024],
    alumno(9, "AAA1001-1", "AAA1001", carrera=(rut(9), "")),
)
ARCHIVO = archivo(*FILAS)


def limpio(texto: str) -> None:
    """Ni un RUT, escrito de ninguna forma, ni el promedio."""
    assert texto
    for nn in range(1, 10):
        for forma in (f"999999{nn:02d}", f"99.999.9{nn:02d}"):
            assert forma not in texto, forma
    assert "6.4137" not in texto and "6,4137" not in texto


def con_rut(**cambios) -> bytes:
    """La planilla mínima con el RUT y el promedio en ALUMNOS, también en columnas que no son las suyas."""
    return planilla_minima(ALUMNOS=[ENCABEZADOS, *FILAS], **cambios)


def test_la_prueba_sabe_encontrarlo() -> None:
    for texto in (rut(1), rut(1, "normal"), rut(1, "suelto"), str(PROMEDIO)):
        with pytest.raises(AssertionError):
            limpio(f"x {texto} x")


def test_no_llega_al_escenario_ni_a_sus_respuestas(tmp_path) -> None:
    c = cliente(tmp_path)
    r = importar(c, con_rut())
    assert r.status_code == 201
    url = f"/escenarios/{r.json()['escenarioId']}"
    p = predecir(c, url, 1)
    assert p.status_code == 200, p.text
    guardado, = tmp_path.glob("*.json")
    for texto in (guardado.read_text(encoding="utf-8"), r.text, p.text, c.get(url).text, c.get(f"{url}/prediccion").text,
                  c.get(f"{url}/fotografia").text, c.get("/escenarios").text):
        limpio(texto)


@pytest.mark.parametrize("forma", ["puntos", "normal", "suelto", "comas", "numero"])
@pytest.mark.parametrize("columna", range(1, 6))
def test_un_rut_en_otra_columna_salta_la_fila(tmp_path, columna, forma) -> None:
    """V-03 y V-26: en cualquiera de las 5 columnas, para la predicción y para el histórico."""
    valor = {"comas": rut(1).replace(".", ","), "numero": int(rut(1, "suelto"))}.get(forma) or rut(1, forma)
    fila = alumno(2, "AAA1001-1", "AAA1001")
    fila[columna] = valor
    contenido = planilla_minima(ALUMNOS=[ENCABEZADOS, alumno(3, "AAA1001-1", "AAA1001"), fila])
    c = cliente(tmp_path)
    r = importar(c, contenido)
    assert r.status_code == 201
    avisos = r.json()["informe"]["avisos"]
    assert [(a["nivel"], a["codigo"], a["celda"]) for a in avisos if a["hoja"] == "ALUMNOS"] == [
        ("salto_fila", "tipo_invalido", f"{'ABCDEF'[columna]}3")]
    guardado, = tmp_path.glob("*.json")
    assert len(json.loads(guardado.read_text(encoding="utf-8"))["importacion"]["datos"]["alumnos"]) == 2
    limpio(guardado.read_text(encoding="utf-8") + r.text)
    assert cargado(c, contenido)["alumnos"] == 1


def test_con_las_columnas_corridas_el_lector_no_ve_el_rut(tmp_path) -> None:
    """Falta el primer encabezado y el RUT cae en «carrera», que la predicción muestra si no la reconoce."""
    corridas = [alumno(n, "AAA1001-1", "", 0) for n in range(1, 6)]
    c = cliente(tmp_path)
    r = importar(c, planilla_minima(ALUMNOS=[ENCABEZADOS[1:], *corridas, ["INFORMÁTICA", "", "AAA1001-1", "AAA1001", 0]]))
    url = f"/escenarios/{r.json()['escenarioId']}"
    assert predecir(c, url, 1).status_code == 200
    lector = ingresar(c.app, "lector")
    for ruta in (url, f"{url}/prediccion", f"{url}/fotografia"):
        visto = lector.get(ruta)
        assert visto.status_code == 200
        limpio(visto.text)


def test_no_llega_al_motor(tmp_path, monkeypatch) -> None:
    datos = importar_xlsx(con_rut()).datos
    assert datos is not None and datos.alumnos[0] == ENCABEZADOS[1:6] and {len(f) for f in datos.alumnos} == {5}
    limpio(repr(datos))
    recibido = []
    generar = servicio.generar_prediccion
    monkeypatch.setattr(servicio, "generar_prediccion", lambda *a, **k: recibido.append(repr((a, k))) or generar(*a, **k))
    c = cliente(tmp_path)
    assert predecir(c, f"/escenarios/{importar(c, con_rut()).json()['escenarioId']}", 1).status_code == 200
    assert len(recibido) == 1
    limpio(recibido[0])


def test_no_va_en_un_aviso(tmp_path) -> None:
    c = cliente(tmp_path)
    r = cargar(c, ARCHIVO)
    assert r.status_code == 201
    codigos = {a["codigo"] for a in r.json()["informe"]["avisos"]}
    assert {"rut_vacio", "rut_invalido", "rut_repetido", "tipo_invalido", "fecha_en_celda"} <= codigos
    limpio(r.text)
    r = c.post("/importar", files={"archivo": ("p.xlsx", con_rut())})
    de_alumnos = [a for a in r.json()["informe"]["avisos"] if a["hoja"] == "ALUMNOS"]
    assert [(a["codigo"], a["celda"], a["texto"]) for a in de_alumnos] == [
        ("tipo_invalido", "F10", ""), ("tipo_invalido", "D11", ""), ("fecha_en_celda", "F12", ""), ("tipo_invalido", "B13", "")]
    limpio(r.text)


def test_no_va_en_un_mensaje_de_error_ni_en_un_registro(tmp_path, monkeypatch, caplog, capfd) -> None:
    caplog.set_level(logging.DEBUG)
    c = cliente(tmp_path)
    respuestas = [cargar(c, ARCHIVO), cargar(c, ARCHIVO), cargar(c, archivo(alumno(1), alumno(rut_malo(2)), alumno(rut_malo(3)))),
                  cargar(c, archivo(alumno(1), encabezados=[rut(1), rut(2)])), cargar(c, ARCHIVO, columna_ingreso=rut(1)),
                  cargar(c, ARCHIVO, rut(1)), cargar(c, ARCHIVO, reemplazar=rut(1)), cargar(c, ARCHIVO, siglas_con_guion=rut(1, "suelto")),
                  c.get("/alumnos/cargas"), c.get("/acciones")]

    leer = importar_alumnos(ARCHIVO, ENCABEZADOS[-1]).alumnos
    limpio(repr(leer))
    limpio(str(leer[0]))
    modulo_guardar = modulo.Alumnos.guardar

    def repetido(self, periodo, alumnos, *resto):
        return modulo_guardar(self, periodo, [*alumnos, alumnos[0]], *resto)  # choca con UNIQUE (periodo, rut)

    monkeypatch.setattr(modulo.Alumnos, "guardar", repetido)
    respuestas.append(cargar(c, ARCHIVO, "2025-1"))
    monkeypatch.setattr(modulo.Alumnos, "guardar", lambda self, p, a, *r: (_ for _ in ()).throw(RuntimeError(f"{a[0]}")))
    respuestas.append(cargar(c, ARCHIVO, "2025-1"))
    assert [r.status_code for r in respuestas] == [201, 409, 422, 422, 422, 422, 422, 422, 200, 200, 500, 500]
    for r in respuestas:
        limpio(r.text)
    salida = capfd.readouterr()
    for registro in caplog.records:
        registro.exc_text = registro.exc_text or (logging.Formatter().formatException(registro.exc_info) if registro.exc_info else "")
    limpio(" ".join([caplog.text, salida.out, salida.err, *(r.exc_text or "" for r in caplog.records)]))


def test_no_va_en_el_pedido_a_la_ia(tmp_path) -> None:
    pedidos: list[dict] = []

    def pedir(llave: str, pedido: dict) -> Respuesta:
        pedidos.append(pedido)
        return Respuesta(json.dumps({"sql": SALAS, "motivo": ""}), 1, 1)

    c = ingresar(crear_app(tmp_path / "e", tmp_path / "bd", entorno(tmp_path / "llave.txt"), pedir))
    assert c.post("/historico/ia", json={"pregunta": "¿Quiénes son los mejores?"}).status_code == 200
    cargado(c, ARCHIVO)
    assert c.post("/historico/ia", json={"pregunta": "¿Quiénes son los mejores?"}).status_code == 200
    assert pedidos[0] == pedidos[1]  # lo cargado no cambia nada de lo que sale
    texto = json.dumps(pedidos, ensure_ascii=False)
    limpio(texto)
    assert "promedio_ponderado" in texto


def test_la_descripcion_de_las_vistas_no_trae_ejemplos_de_rut() -> None:
    from app.historico.consola import esquema
    from app.historico.pregunta import trae_rut

    textos = [t for v in esquema()["vistas"] for t in (v["queEs"], *(x["queEs"] for x in v["columnas"]))]
    assert not any(trae_rut(t) for t in textos)
    assert not trae_rut((RAIZ / "specs" / "historico-ia" / "pedido-ejemplo.json").read_text(encoding="utf-8"))


def test_no_va_en_lo_que_se_exporta(tmp_path) -> None:
    c = cliente(tmp_path)
    cargado(c, ARCHIVO, "2027-1")
    url = f"/escenarios/{importar(c, con_rut()).json()['escenarioId']}"
    assert predecir(c, url, 1).status_code == 200
    hay = c.get(f"{url}/exportar")
    limpio(hay.text)
    tablas = [t["tabla"] for t in hay.json()["tablas"] if t["disponible"]]
    assert tablas
    for t in tablas:
        r = c.post(f"{url}/exportar", json={"tablas": [t], "formato": "csv"})
        assert r.status_code == 200, r.text
        limpio(r.content.decode("utf-8-sig") + "-")
    r = c.post(f"{url}/exportar", json={"tablas": tablas})
    assert r.status_code == 200, r.text
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        for parte in z.namelist():
            limpio(z.read(parte).decode("utf-8", "replace") + "-")


def test_solo_esta_en_la_tabla_de_alumnos(tmp_path) -> None:
    c = cliente(tmp_path)
    cargado(c, ARCHIVO, "2027-1")
    url = f"/escenarios/{importar(c, con_rut()).json()['escenarioId']}"
    assert predecir(c, url, 1).status_code == 200
    archivado(c, url, 2)
    for tabla in objetos(tmp_path, "table"):
        texto = repr(sql(tmp_path, f"SELECT * FROM {tabla}"))
        if tabla == "t_alumnos":
            assert rut(1, "normal") in texto and str(PROMEDIO) in texto
        else:
            limpio(texto)
    app_db = carpeta_bd(tmp_path) / "app.db"
    with closing(sqlite3.connect(app_db)) as con:
        limpio("\n".join(con.iterdump()))
    otros = [p for p in (*tmp_path.rglob("*"), *carpeta_bd(tmp_path).rglob("*")) if p.is_file() and not p.name.startswith("datos.db")]
    for p in otros:
        limpio(Path(p).read_bytes().decode("latin-1"))
