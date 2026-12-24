"""La IA: de la pregunta al script (Sesión BD5, specs/historico-ia/SPEC.md). Siempre con un proveedor simulado."""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

import anthropic
import httpx2
import pytest
from fastapi.testclient import TestClient

from apoyo_escenario import carpeta_bd, ingresar, predecir
from apoyo_historico import archivado, crear, sql
from apoyo_importacion import RAIZ
from app.historico import claude, consola, gasto, ia, pregunta
from app.historico.claude import ErrorProveedor, Respuesta
from app.main import crear_app
from servidor_ia_simulada import SALAS, entorno

PREGUNTA = "¿Qué salas se usaron más en el último periodo?"
EJEMPLO = RAIZ / "specs" / "historico-ia" / "pedido-ejemplo.json"
RUT = "12.345.678-5"  # inventado


class Simulado:
    """El proveedor: guarda lo que se le envía y responde lo que se le diga."""

    def __init__(self) -> None:
        self.pedidos: list[dict] = []
        self.llaves: list[str] = []
        self.responde: object = {"sql": SALAS, "motivo": ""}
        self.tokens = (5000, 1500)

    def __call__(self, llave: str, pedido: dict) -> Respuesta:
        self.llaves.append(llave)
        self.pedidos.append(pedido)
        if isinstance(self.responde, Exception):
            raise self.responde
        texto = self.responde if isinstance(self.responde, str | None) else json.dumps(self.responde)
        return Respuesta(texto, *self.tokens)


class Caso:
    def __init__(self, carpeta: Path, **cambios: str) -> None:
        self.carpeta = carpeta
        self.simulado = Simulado()
        self.llave = carpeta.parent / f"{carpeta.name}-llave.txt"
        self.entorno = entorno(self.llave, **cambios)
        self.app = crear_app(carpeta, carpeta_bd(carpeta), self.entorno, self.simulado)
        self.c = ingresar(self.app)

    def pedir(self, texto: str = PREGUNTA, c: TestClient | None = None):
        return (c or self.c).post("/historico/ia", json={"pregunta": texto})

    def rechazo(self, texto: str = PREGUNTA) -> tuple[int, str]:
        r = self.pedir(texto)
        assert set(r.json()) == {"codigo", "mensaje"} and r.json()["mensaje"], r.text
        return r.status_code, r.json()["codigo"]

    def gastado(self) -> list[tuple]:
        with self.app.state.cuentas.base.leer() as con:
            return [tuple(f) for f in con.execute("SELECT mes, microdolares, pedidos FROM gasto_ia ORDER BY mes")]

    def consola_responde(self) -> bool:
        return self.c.post("/historico/consola", json={"sql": "SELECT count(*) FROM salas"}).status_code == 200


@pytest.fixture
def caso(tmp_path) -> Caso:
    return Caso(tmp_path)


@pytest.fixture
def archivada(caso) -> Caso:
    url = crear(caso.c)
    assert predecir(caso.c, url, 1, N_SIMULACIONES=4).status_code == 200
    archivado(caso.c, url, 2)
    return caso


# --- Lo que se envía ---


def test_entrega_el_script_y_no_lo_corre(archivada, monkeypatch) -> None:
    corridas = []
    correr = consola.Consola.correr
    monkeypatch.setattr(consola.Consola, "correr", lambda self, s: corridas.append(s) or correr(self, s))
    r = archivada.pedir()
    assert r.status_code == 200 and r.json() == {"sql": SALAS, "aviso": None}
    assert corridas == [f"EXPLAIN {SALAS}"]
    assert archivada.simulado.llaves == ["llave-inventada"]


def test_no_se_envia_ninguna_fila_ni_valor(archivada) -> None:
    """Ningún valor de texto de ninguna tabla, salvo los que ya están en la descripción escrita del esquema."""
    archivada.pedir()
    enviado = json.dumps(archivada.simulado.pedidos, ensure_ascii=False)
    fijo = EJEMPLO.read_text(encoding="utf-8")
    valores = set()
    for (tabla,) in sql(archivada.carpeta, "SELECT name FROM sqlite_schema WHERE type = 'table' AND name LIKE 't!_%' ESCAPE '!'"):
        valores |= {v for fila in sql(archivada.carpeta, f"SELECT * FROM {tabla}") for v in fila if isinstance(v, str)}
    propios = {v for v in valores if len(v) > 3 and v not in fijo}
    assert {"ANA PEREZ", "IBC 2-C"} <= propios and len(propios) > 20
    assert [v for v in propios if v in enviado] == []
    assert "administrador@" not in enviado and "llave-inventada" not in enviado


def test_lo_enviado_es_igual_con_la_base_vacia(caso, tmp_path) -> None:
    caso.pedir()
    vacia = caso.simulado.pedidos[0]
    archivado(caso.c, crear(caso.c))
    caso.pedir()
    assert caso.simulado.pedidos[1] == vacia


def test_el_ejemplo_del_spec_es_lo_que_se_envia(caso, monkeypatch) -> None:
    monkeypatch.setattr(pregunta, "funciones", lambda: sorted(consola.FUNCIONES))  # las del ejemplo: todas
    caso.pedir()
    assert caso.simulado.pedidos == [json.loads(EJEMPLO.read_text(encoding="utf-8"))]


def test_el_pedido_explica_la_consola(caso) -> None:
    caso.pedir()
    (pedido,) = caso.simulado.pedidos
    assert pedido["messages"] == [{"role": "user", "content": PREGUNTA}]
    assert json.dumps(consola.esquema(), ensure_ascii=False) in pedido["system"]
    for texto in ("SQLite", "Una sola consulta", "Sin parámetros", "«t_»"):
        assert texto in pedido["system"]
    ofrecidas = set(re.search(r"<funciones>\n(.*)\n</funciones>", pedido["system"])[1].split(", "))
    assert {"count", "coalesce", "instr"} <= ofrecidas <= consola.FUNCIONES


def test_modelo_y_razonamiento_salen_de_la_configuracion(tmp_path) -> None:
    caso = Caso(tmp_path, IA_MODELO="otro-modelo", IA_ESFUERZO="low")
    caso.pedir()
    (pedido,) = caso.simulado.pedidos
    assert (pedido["model"], pedido["output_config"]["effort"]) == ("otro-modelo", "low")


def test_solo_se_ofrecen_funciones_que_el_servidor_tiene(monkeypatch) -> None:
    """La versión de SQLite del servidor puede ser anterior a la de esta máquina."""
    monkeypatch.setattr(consola, "FUNCIONES", {"count", "funcion_que_no_existe"})
    pregunta.funciones.cache_clear()
    try:
        assert pregunta.funciones() == ["count"]
    finally:
        pregunta.funciones.cache_clear()


# --- Quién entra y qué pregunta ---


def test_solo_administradores(caso) -> None:
    assert caso.pedir(c=ingresar(caso.app, "lector")).status_code == 403
    assert caso.pedir(c=TestClient(caso.app, base_url="https://testserver")).status_code == 401
    assert caso.simulado.pedidos == [] and caso.gastado() == []


CON_RUT = [RUT, "12345678-5", "12345678K", "12345678-k", "123456785", "12345678", "1.234.567-8", "1234567", "12 345 678 - 5",
           "RUT12345678-5", "12.345678-9", "12.345.678", "12,345,678-5", "12-345-678-5", "12. 345. 678-5", "12.345.678–5",
           "12345678−5", "１２３４５６７８-５", "12.345\u200b.678-5", "12\u00a0345\u00a0678-5", "12.345.\u00ad678-5", "12．345．678-5",
           "12  345  678-5", "12  345  678", "12 . 345 . 678 - 5", "12.345-678-5", "12’345’678-5", "12/345/678-5", "12_345_678",
           "12345.678", "12.345678", "12.345 678", "12 345.678", "(12)(345)(678)-5", "1\ufe0f2\ufe0f345678-5"]
SIN_RUT = [PREGUNTA, "entre 2025-1 y 2027-1", "2025 2026 2027", "AAA1001-100 y AAA1001-01", "AAA1001 100 alumnos",
           "FIN100-1401 o FIN100-14", "2027-1 100 200", "salas de 20, 100 o 200", "salas de 20, 100, 200 alumnos", "el 2027-03-15",
           "10 000 alumnos", "salas de AAA1001 2027-1", "2026 2027-1", "semestres 1 2 3 4 5 6 7 8", "20; 100; 200",
           "20.000 o 30.000", "AAA1001-01, 100 alumnos", "AAA1001.100", "AAA1001/200", "¿Cuántas horas dicta Ana Pérez?"]


@pytest.mark.parametrize("texto", CON_RUT)
def test_con_un_rut_no_sale(caso, texto) -> None:
    assert caso.rechazo(f"¿Qué cursa {texto}?") == (422, "pregunta_con_rut")
    assert texto not in caso.pedir(f"¿Qué cursa {texto}?").text
    assert caso.simulado.pedidos == [] and caso.gastado() == []


@pytest.mark.parametrize("texto", SIN_RUT)
def test_sin_un_rut_sale_tal_cual(caso, texto) -> None:
    assert caso.pedir(texto).status_code == 200
    assert caso.simulado.pedidos[0]["messages"][0]["content"] == texto


@pytest.mark.parametrize(("texto", "codigo"), [("  \n", "pregunta_vacia"), ("a" * 2001, "pregunta_demasiado_larga")])
def test_preguntas_que_no_salen(caso, texto, codigo) -> None:
    assert caso.rechazo(texto) == (422, codigo) and caso.simulado.pedidos == []


def test_medio_caracter_y_pedido_mal_formado(caso) -> None:
    def crudo(cuerpo: str):
        r = caso.c.post("/historico/ia", content=cuerpo, headers={"content-type": "application/json"})
        return r.status_code, r.json()["codigo"]

    assert crudo('{"pregunta": "\\ud800"}') == (422, "pregunta_invalida")
    assert crudo('{"pregunta": 5}') == (422, "pedido_mal_formado")
    assert crudo("{}") == (422, "pedido_mal_formado")
    assert caso.pedir("a" * 2000).status_code == 200


# --- La configuración y la llave ---


def test_sin_configurar_la_consola_sigue(tmp_path) -> None:
    c = ingresar(crear_app(tmp_path, carpeta_bd(tmp_path)))
    r = c.post("/historico/ia", json={"pregunta": PREGUNTA})
    assert (r.status_code, r.json()["codigo"]) == (503, "ia_sin_configurar")
    assert c.post("/historico/consola", json={"sql": "SELECT * FROM salas"}).status_code == 200


def test_la_llave_se_lee_en_cada_pregunta(caso) -> None:
    caso.llave.unlink()
    r = caso.pedir()
    assert (r.status_code, r.json()["codigo"]) == (503, "ia_sin_configurar") and "falta la llave" in r.json()["mensaje"]
    assert str(caso.llave) not in r.text and caso.consola_responde()
    entorno(caso.llave)
    assert caso.pedir().status_code == 200


@pytest.mark.parametrize("contenido", ["", "\n", "dos palabras", "llave\notra", "«llave»"])
def test_un_archivo_de_llave_malo(caso, contenido) -> None:
    caso.llave.write_text(contenido, encoding="utf-8")
    assert caso.rechazo() == (503, "ia_sin_configurar") and caso.simulado.pedidos == []


@pytest.mark.skipif(os.name != "posix", reason="permisos de POSIX")
@pytest.mark.parametrize("modo", [0o640, 0o604, 0o660])
def test_una_llave_que_otros_pueden_leer(caso, modo) -> None:
    caso.llave.chmod(modo)
    r = caso.pedir()
    assert r.json()["codigo"] == "ia_sin_configurar" and "chmod 600" in r.json()["mensaje"]
    assert caso.simulado.pedidos == []


def test_una_llave_dentro_del_repositorio(tmp_path, monkeypatch) -> None:
    caso = Caso(tmp_path)
    monkeypatch.setattr(ia, "REPOSITORIO", caso.llave.parent.resolve())
    assert "repositorio" in caso.pedir().json()["mensaje"] and caso.simulado.pedidos == []


@pytest.mark.parametrize("cambio", [{"IA_TOPE_USD": "diez"}, {"IA_TOPE_USD": "-1"}, {"IA_TOPE_USD": "inf"}, {"IA_TOPE_USD": "7,5"},
                                    {"IA_PRECIO_SALIDA": "0"}, {"IA_PRECIO_ENTRADA": "nan"}, {"IA_ESFUERZO": "mucho"},
                                    {"IA_MODELO": " "}, {"IA_LLAVE": ""}])
def test_una_configuracion_mala_solo_apaga_la_ia(tmp_path, cambio) -> None:
    caso = Caso(tmp_path, **cambio)
    r = caso.pedir()
    assert (r.status_code, r.json()["codigo"]) == (503, "ia_sin_configurar") and next(iter(cambio)) in r.json()["mensaje"]
    assert caso.simulado.pedidos == [] and caso.consola_responde()


# --- El gasto ---


def maximo(texto: str = PREGUNTA) -> int:
    largo = len(json.dumps(pregunta.armar(texto, "claude-haiku-5-5", "medium"), ensure_ascii=False).encode())
    return -(-largo // 10) + 4000  # 0,10 por token de entrada y 0,50 por los 8000 de salida, en millonésimas


def dolares(micro: int) -> str:
    return f"{micro / 1_000_000:.6f}"


def test_se_anota_lo_que_costo(caso) -> None:
    caso.pedir()
    assert caso.gastado() == [(gasto.mes_actual(), 1250, 1)]  # 5000 × 0,10 + 1500 × 0,50
    caso.simulado.tokens = (1, 1)
    caso.pedir()
    assert caso.gastado() == [(gasto.mes_actual(), 1251, 2)]  # hacia arriba


def test_el_tope_justo(tmp_path) -> None:
    caso = Caso(tmp_path, IA_TOPE_USD=dolares(maximo()))
    assert caso.pedir().status_code == 200
    r = caso.pedir()
    assert (r.status_code, r.json()["codigo"]) == (409, "ia_tope_alcanzado")
    assert len(caso.simulado.pedidos) == 1 and caso.gastado()[0][1:] == (1250, 1) and caso.consola_responde()


def test_un_tope_que_no_alcanza_ni_para_una(tmp_path) -> None:
    caso = Caso(tmp_path, IA_TOPE_USD=dolares(maximo() - 1))
    assert caso.rechazo() == (409, "ia_tope_alcanzado") and caso.gastado() == [] and caso.simulado.pedidos == []


def test_el_tope_en_cero_apaga_la_ia(tmp_path) -> None:
    assert Caso(tmp_path, IA_TOPE_USD="0").rechazo() == (409, "ia_tope_alcanzado")


def test_cambia_el_mes_y_el_tope(tmp_path, monkeypatch) -> None:
    caso = Caso(tmp_path, IA_TOPE_USD=dolares(maximo()))
    for modulo in (gasto, ia):
        monkeypatch.setattr(modulo, "mes_actual", lambda: "2026-12")
    assert caso.pedir().status_code == 200
    assert "US$0,00" in caso.pedir().json()["mensaje"] and "1 de enero" in caso.pedir().json()["mensaje"]
    monkeypatch.setattr(gasto, "mes_actual", lambda: "2027-01")
    assert caso.pedir().status_code == 200
    assert caso.gastado() == [("2026-12", 1250, 1), ("2027-01", 1250, 1)]
    otra = crear_app(tmp_path, carpeta_bd(tmp_path), {**caso.entorno, "IA_TOPE_USD": "20"}, caso.simulado)  # reiniciada
    assert caso.pedir(c=ingresar(otra)).status_code == 200


def test_dos_a_la_vez_y_solo_cabe_una(tmp_path) -> None:
    """La primera está esperando a la IA cuando llega la segunda: lo reservado ya cuenta."""
    caso = Caso(tmp_path, IA_TOPE_USD=dolares(maximo() + 1300))
    llego, seguir = threading.Event(), threading.Event()

    def lento(llave: str, pedido: dict) -> Respuesta:
        llego.set()
        assert seguir.wait(20)
        return caso.simulado(llave, pedido)

    app = crear_app(tmp_path, carpeta_bd(tmp_path), caso.entorno, lento)
    c, salida = ingresar(app), []
    hilo = threading.Thread(target=lambda: salida.append(caso.pedir(c=c).status_code))
    hilo.start()
    try:
        assert llego.wait(20)
        assert caso.pedir(c=ingresar(app)).json()["codigo"] == "ia_tope_alcanzado"
    finally:
        seguir.set()
        hilo.join(20)
    assert salida == [200] and caso.pedir(c=c).status_code == 200  # al ajustar, vuelve a caber


def test_ocupada_y_despues_libre(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(ia, "A_LA_VEZ", 1)
    caso = Caso(tmp_path)
    llego, seguir = threading.Event(), threading.Event()

    def lento(_llave: str, _pedido: dict) -> Respuesta:
        llego.set()
        assert seguir.wait(20)
        raise ErrorProveedor

    app = crear_app(tmp_path, carpeta_bd(tmp_path), caso.entorno, lento)
    c = ingresar(app)
    hilo = threading.Thread(target=lambda: caso.pedir(c=c))
    hilo.start()
    try:
        assert llego.wait(20)
        r = caso.pedir(c=ingresar(app))
        assert (r.status_code, r.json()["codigo"]) == (409, "ia_ocupada")
        assert ingresar(app).post("/historico/consola", json={"sql": "SELECT * FROM salas"}).status_code == 200
    finally:
        seguir.set()
        hilo.join(20)
    assert caso.pedir(c=c).json()["codigo"] == "ia_no_disponible"  # el turno se devolvió


# --- Lo que responde la IA ---


@pytest.mark.parametrize(("error", "codigo", "queda"), [
    (ErrorProveedor(), "ia_no_disponible", 0),
    (ErrorProveedor(llave_rechazada=True), "ia_llave_rechazada", 0),
    (ErrorProveedor(cobrado=True), "ia_no_disponible", maximo()),  # no se sabe si se cobró
])
def test_errores_del_proveedor(caso, error, codigo, queda) -> None:
    caso.simulado.responde = error
    assert caso.rechazo() == (503, codigo)
    assert caso.gastado() == [(gasto.mes_actual(), queda, 1)] and caso.consola_responde()


@pytest.mark.parametrize("responde", [None, "", "no es JSON", "[]", '{"sql": "SELECT 1"}', '{"sql": null, "motivo": ""}',
                                      {"sql": " ", "motivo": ""}, {"sql": "SELECT '\ud800'", "motivo": ""},
                                      {"sql": "", "motivo": "\ud800"}])
def test_sin_script_se_cobra_igual(caso, responde) -> None:
    caso.simulado.responde = responde
    assert caso.rechazo() == (422, "ia_sin_script") and caso.gastado()[0][1] == 1250


def test_la_ia_dice_por_que_no_se_puede(caso) -> None:
    caso.simulado.responde = {"sql": "", "motivo": "El histórico no guarda quién egresó."}
    assert caso.pedir().json() == {"codigo": "ia_sin_script",
                                   "mensaje": "La IA no entregó un script. El histórico no guarda quién egresó."}


@pytest.mark.parametrize(("script", "codigo"), [
    ("SELECT sala FROM salas", "sql_invalido"),
    ("SELECT * FROM salas; SELECT * FROM bloques", "sql_invalido"),
    ("SELECT * FROM salas WHERE periodo = ?", "sql_invalido"),
    ("SELECT zeroblob(5)", "sql_no_permitido"),
    ("DELETE FROM t_salas", "sql_no_permitido"),
    ("ATTACH 'app.db' AS otra", "sql_no_permitido"),
    ("PRAGMA query_only = 0", "sql_no_permitido"),
    ("SELECT * FROM sqlite_master", "sql_no_permitido"),
    ("-- solo un comentario", "sql_invalido"),
    ("SELECT '" + "a" * 20_000 + "' FROM salas", "sql_demasiado_largo"),
    ("SELECT count(*) FROM T_Clases", "script_con_tablas_internas"),
])
def test_un_script_malo_se_entrega_con_aviso(archivada, script, codigo) -> None:
    antes = sql(archivada.carpeta, "SELECT count(*) FROM t_salas")
    archivada.simulado.responde = {"sql": script, "motivo": ""}
    r = archivada.pedir()
    assert r.status_code == 200 and r.json()["sql"] == script
    assert r.json()["aviso"]["codigo"] == codigo and r.json()["aviso"]["mensaje"]
    assert sql(archivada.carpeta, "SELECT count(*) FROM t_salas") == antes


def test_revisar_no_corre_el_script(caso) -> None:
    """Un CTE sin fin tardaría 10 segundos y daría ``tiempo_agotado``."""
    caso.simulado.responde = {"sql": "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) SELECT count(*) FROM r",
                              "motivo": ""}
    assert caso.pedir().json()["aviso"] is None


def test_si_la_consola_no_puede_revisar(caso, monkeypatch) -> None:
    monkeypatch.setattr(consola, "A_LA_VEZ", 0)
    app = crear_app(caso.carpeta, carpeta_bd(caso.carpeta), caso.entorno, caso.simulado)
    r = caso.pedir(c=ingresar(app))
    assert r.json()["sql"] == SALAS and r.json()["aviso"]["codigo"] == "script_sin_revisar"


# --- El SDK de verdad, con un transporte simulado: nada sale a la red ---


def respuesta_api(texto: str = '{"sql": "SELECT 1", "motivo": ""}', fin: str = "end_turn") -> dict:
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-haiku-5-5", "stop_reason": fin,
            "stop_sequence": None, "content": [{"type": "thinking", "thinking": "", "signature": "x"},
                                               {"type": "text", "text": texto}],
            "usage": {"input_tokens": 5123, "output_tokens": 1456}}


def por_http(responder) -> tuple[list[httpx2.Request], anthropic.DefaultHttpxClient]:
    pedidos: list[httpx2.Request] = []

    def manejar(pedido: httpx2.Request) -> httpx2.Response:
        pedidos.append(pedido)
        return responder(pedido)

    return pedidos, anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(manejar))


CUERPO = pregunta.armar(PREGUNTA, "claude-haiku-5-5", "medium")


def test_los_bytes_que_salen(monkeypatch) -> None:
    """Ni una variable de otro proyecto de la cuenta desvía el pedido ni cambia la llave."""
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://otra.invalid")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "otra-llave")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "otro-token")
    monkeypatch.setenv("ANTHROPIC_CUSTOM_HEADERS", "x-api-key: otra-llave\nX-Otro: otro-token")
    pedidos, transporte = por_http(lambda _: httpx2.Response(200, json=respuesta_api()))
    assert claude.pedir("llave-inventada", CUERPO, transporte) == ('{"sql": "SELECT 1", "motivo": ""}', 5123, 1456)
    (pedido,) = pedidos
    assert (pedido.method, str(pedido.url)) == ("POST", "https://api.anthropic.com/v1/messages")
    assert json.loads(pedido.content) == CUERPO
    cabeceras = str(pedido.headers.raw)
    assert "llave-inventada" in cabeceras and "otra-llave" not in cabeceras and "otro-token" not in cabeceras


@pytest.mark.parametrize("fin", ["max_tokens", "refusal", "schema_enforcement_failed"])
def test_una_respuesta_a_medias_se_cobra_y_no_se_usa(fin) -> None:
    _, transporte = por_http(lambda _: httpx2.Response(200, json=respuesta_api("{", fin)))
    assert claude.pedir("llave-inventada", CUERPO, transporte) == (None, 5123, 1456)


def _se_corta(pedido: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadTimeout(PREGUNTA, request=pedido)


def _estado(numero: int):
    return lambda _: httpx2.Response(numero, json={"type": "error", "error": {"type": "un_error", "message": PREGUNTA}})


@pytest.mark.parametrize(("responder", "rechazada", "cobrado"), [
    (_estado(401), True, False), (_estado(403), True, False), (_estado(400), False, False), (_estado(429), False, False),
    (_estado(500), False, False), (_estado(529), False, False), (_se_corta, False, True),
    (lambda _: httpx2.Response(200, text="no es JSON"), False, True)])
def test_errores_de_la_api(responder, rechazada, cobrado, caplog) -> None:
    caplog.set_level(logging.DEBUG)
    pedidos, transporte = por_http(responder)
    with pytest.raises(ErrorProveedor) as e:
        claude.pedir("llave-inventada", CUERPO, transporte)
    assert (e.value.llave_rechazada, e.value.cobrado) == (rechazada, cobrado)
    assert len(pedidos) == 1  # sin reintentos: se pagaría dos veces
    assert "ia: " in caplog.text and PREGUNTA not in caplog.text and "llave-inventada" not in caplog.text


# --- Los registros ---


def test_nada_queda_en_un_registro(caso, caplog) -> None:
    caplog.set_level(logging.DEBUG)
    nombre = "PERSONA INVENTADA"
    casos: list[object] = [{"sql": f"SELECT '{nombre}' FROM salas", "motivo": ""}, {"sql": "", "motivo": nombre}, nombre,
                           ErrorProveedor(), ErrorProveedor(cobrado=True)]
    for responde in casos:
        caso.simulado.responde = responde
        caso.pedir(f"¿Qué dicta {nombre}?")
    caso.pedir(f"{nombre} {RUT}")
    assert len(caso.simulado.pedidos) == 5
    assert nombre not in caplog.text and RUT not in caplog.text and "llave-inventada" not in caplog.text
    archivos = [a for a in carpeta_bd(caso.carpeta).iterdir() if nombre.encode() in a.read_bytes()]
    assert archivos == []


def test_con_el_registro_del_sdk_en_debug() -> None:
    """``ANTHROPIC_LOG`` se lee al importar: hace falta otro proceso. Sin la protección, el SDK escribe el pedido."""
    guion = """
import anthropic, httpx2, logging
from app.historico import claude
def m(p): return httpx2.Response(500, json={"error": {"type": "x", "message": "PERSONA"}})
t = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(m))
if not PROTEGIDO:
    [logging.getLogger(n).setLevel(logging.DEBUG) for n in ("anthropic", "httpx2")]
try:
    claude.pedir("llave", {"model": "m", "max_tokens": 5, "messages": [{"role": "user", "content": "PERSONA"}]}, t)
except claude.ErrorProveedor:
    print("fin")
"""
    def correr(protegido: bool) -> str:
        r = subprocess.run([sys.executable, "-c", f"PROTEGIDO = {protegido}\n{guion}"], capture_output=True, text=True,
                           cwd=RAIZ / "backend", env={**os.environ, "ANTHROPIC_LOG": "debug"}, timeout=60, check=True)
        assert "fin" in r.stdout
        return r.stdout + r.stderr

    assert "PERSONA" in correr(False)  # la prueba detecta la fuga
    assert "PERSONA" not in correr(True)


# --- El despliegue ---


def test_el_despliegue_pasa_todas_las_variables() -> None:
    comun = (RAIZ / "deploy" / "comun.sh").read_text(encoding="utf-8")
    ejemplo = (RAIZ / "deploy" / "config.env.ejemplo").read_text(encoding="utf-8")
    for nombre in ("IA_LLAVE", "IA_MODELO", "IA_ESFUERZO", "IA_TOPE_USD", "IA_PRECIO_ENTRADA", "IA_PRECIO_SALIDA"):
        assert f'{nombre}="${nombre}"' in comun and re.search(rf"^{nombre}=", comun, re.M) and re.search(rf"^{nombre}=", ejemplo, re.M)
