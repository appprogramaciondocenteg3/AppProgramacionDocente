"""El ingreso, los permisos y la excepción autorizada (Sesión 13d, specs/ingreso/SPEC.md)."""

from __future__ import annotations

import io
import json
import logging
import re
import zipfile

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from apoyo_escenario import CLAVE, carpeta_bd, cliente, crear_b, ingresar, predecir
from app.cuentas import contrasenas
from app.cuentas.guardia import COOKIE
from app.cuentas.intentos import POR_CORREO, POR_ORIGEN, VENTANA
from app.cuentas.servicio import DURACION
from app.main import crear_app

ADMIN, LECTOR = "administrador@ejemplo.invalid", "lector@ejemplo.invalid"
OTRA = "otra-clave-inventada"
CONSULTAS = {"choques", "sugerencias", "analisis", "simular", "agregar/simular", "exportar"}


class Reloj:
    t = 1_800_000_000.0

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def app(tmp_path):
    return crear_app(tmp_path / "escenarios", tmp_path / "bd")


def nuevo(app) -> TestClient:
    return TestClient(app, base_url="https://testserver", raise_server_exceptions=False)


def entrar(c, correo=ADMIN, contrasena=CLAVE, **cabeceras):
    return c.post("/sesion", json={"correo": correo, "contrasena": contrasena}, headers=cabeceras)


def error(r, estado, codigo):
    assert r.status_code == estado and r.json()["codigo"] == codigo, r.text
    assert r.json()["mensaje"]


def todas(app) -> list[tuple[str, str]]:
    """Cada ruta de la aplicación, con un id cualquiera."""
    rutas = [(m.upper(), re.sub(r"\{\w+\}", "1", ruta)) for ruta, metodos in app.openapi()["paths"].items()
             for m in metodos]
    assert len(rutas) > 35
    return [*rutas, ("GET", "/docs"), ("GET", "/redoc"), ("GET", "/openapi.json"), ("GET", "/no-existe"),
            ("POST", "/escenarios/1/ruta-nueva")]


# --- Permisos ---


def test_sin_sesion_cada_ruta_da_401(app) -> None:
    c = nuevo(app)
    publicas = {("GET", "/salud"), ("POST", "/sesion"), ("DELETE", "/sesion")}
    assert publicas <= set(todas(app))
    for metodo, ruta in set(todas(app)) - publicas:
        error(c.request(metodo, ruta), 401, "sin_sesion")
    assert c.get("/salud").status_code == 200 and c.delete("/sesion").status_code == 204


def test_el_lector_solo_consulta(app) -> None:
    c = ingresar(app, "lector")
    negadas = set()
    for metodo, ruta in todas(app):
        if ruta == "/sesion":
            continue
        r = c.request(metodo, ruta, json={} if metodo != "GET" else None)
        if r.status_code == 403:
            error(r, 403, "sin_permiso")
            negadas.add((metodo, ruta))
    permitidas = {x for x in todas(app) if x[0] == "GET" and x[1].startswith("/escenarios/")}
    permitidas |= {("POST", f"/escenarios/1/{x}") for x in CONSULTAS}
    permitidas |= {("GET", "/escenarios"), ("GET", "/salud"), ("PUT", "/sesion/contrasena")}
    assert {x for x in todas(app) if x[1] != "/sesion"} - negadas == permitidas


def test_el_lector_ve_el_escenario_y_no_lo_cambia(tmp_path) -> None:
    admin = cliente(tmp_path)
    url = crear_b(admin)
    assert predecir(admin, url, 1).status_code == 200
    lector = ingresar(admin.app, "lector")
    archivo = tmp_path / (url.rsplit("/", 1)[1] + ".json")
    antes = archivo.read_bytes()
    assert lector.get(url).json() == admin.get(url).json()
    assert lector.post(f"{url}/choques", json={}).status_code == 200
    assert lector.post(f"{url}/exportar", json={"tablas": ["celdas"]}).status_code == 200
    mover = {"tipo": "mover", "paralelo": "CCC3003-01", "bloqueDesde": 1, "destino": 24, "salaDestino": 14,
             "excepcion": {}}
    for metodo, ruta, cuerpo in (("POST", "cambios", {"version": 2, "cambio": mover}), ("POST", "deshacer", {"version": 2}),
                                 ("POST", "fotografia", {"version": 2}), ("POST", "prediccion", {"version": 2}),
                                 ("PATCH", "configuracion", {"version": 2, "usarBusquedaLocal": True})):
        error(lector.request(metodo, f"{url}/{ruta}", json=cuerpo), 403, "sin_permiso")
    assert archivo.read_bytes() == antes


def test_sin_sesion_no_se_lee_el_cuerpo(app) -> None:
    """La guardia va antes: 401, y no el 400 o el 422 de un cuerpo que no se entiende."""
    r = nuevo(app).post("/escenarios/1/choques", content=b"{esto no es json",
                        headers={"content-type": "application/json"})
    error(r, 401, "sin_sesion")


@pytest.mark.parametrize("sitio", ["cross-site", "same-site"])
def test_un_pedido_desde_otro_sitio_no_cambia_nada(app, sitio) -> None:
    c = ingresar(app)
    error(c.post("/cuentas", json={}, headers={"sec-fetch-site": sitio}), 403, "origen_no_permitido")
    error(entrar(c, **{"sec-fetch-site": sitio}), 403, "origen_no_permitido")
    assert c.get("/cuentas", headers={"sec-fetch-site": sitio}).status_code == 200
    assert c.post("/cuentas", json={}, headers={"sec-fetch-site": "same-origin"}).status_code == 422


def test_sin_bd_ruta_todo_da_503_salvo_salud(tmp_path) -> None:
    c = nuevo(crear_app(tmp_path))
    assert c.get("/salud").status_code == 200
    for metodo, ruta in (("GET", "/sesion"), ("POST", "/sesion"), ("GET", "/escenarios/1"), ("POST", "/importar")):
        error(c.request(metodo, ruta), 503, "sin_base")


# --- La sesión ---


def test_entrar_salir_y_la_cookie(app) -> None:
    ingresar(app, "lector")
    c = nuevo(app)
    r = entrar(c, f"  {LECTOR.upper()} ")
    assert r.status_code == 200 and r.json() == {
        "correo": LECTOR, "tipo": "lector", "debeCambiarContrasena": False,
        "permisos": {"editar": False, "administrarCuentas": False, "usarConsultas": False}}
    cookie = r.headers["set-cookie"].lower()
    assert all(x in cookie for x in ("httponly", "secure", "samesite=strict", "path=/", f"max-age={DURACION}"))
    assert c.get("/sesion").json() == r.json()
    token = c.cookies[COOKIE]
    assert c.delete("/sesion").status_code == 204 and COOKIE not in c.cookies
    error(c.get("/sesion", headers={"cookie": f"{COOKIE}={token}"}), 401, "sin_sesion")  # se cierra en el servidor


def test_los_permisos_del_administrador(app) -> None:
    assert set(ingresar(app).get("/sesion").json()["permisos"].values()) == {True}


def test_la_sesion_vence_y_sobrevive_a_un_reinicio(tmp_path) -> None:
    c = cliente(tmp_path)
    otra = crear_app(tmp_path, carpeta_bd(tmp_path))
    reiniciado = TestClient(otra, base_url="https://testserver", cookies=c.cookies)
    assert reiniciado.get("/sesion").status_code == 200
    ahora = otra.state.cuentas.reloj()
    otra.state.cuentas.reloj = lambda: ahora + DURACION - 60
    assert reiniciado.get("/sesion").status_code == 200
    otra.state.cuentas.reloj = lambda: ahora + DURACION + 1
    error(reiniciado.get("/sesion"), 401, "sin_sesion")


def test_el_error_no_dice_que_fallo(app) -> None:
    admin = ingresar(app)
    ingresar(app, "lector")
    id_lector = next(x["id"] for x in admin.get("/cuentas").json()["cuentas"] if x["correo"] == LECTOR)
    assert admin.patch(f"/cuentas/{id_lector}", json={"activa": False}).status_code == 200
    c = nuevo(app)
    respuestas = [entrar(c, ADMIN, OTRA), entrar(c, "nadie@ejemplo.invalid"), entrar(c, LECTOR), entrar(c, "")]
    for r in respuestas:
        error(r, 401, "credenciales_invalidas")
    assert len({r.text for r in respuestas}) == 1


@pytest.mark.parametrize("cuerpo", [{}, {"correo": ADMIN}, {"correo": ADMIN, "contrasena": 5},
                                    {"correo": ADMIN, "contrasena": "x" * 5000}, {"correo": [ADMIN], "contrasena": CLAVE}])
def test_un_ingreso_mal_formado_es_un_422(app, cuerpo) -> None:
    error(nuevo(app).post("/sesion", json=cuerpo), 422, "pedido_mal_formado")


def test_un_sustituto_suelto_es_un_422(app) -> None:
    cuerpo = '{"correo": "\\ud800", "contrasena": "\\ud800"}'
    error(nuevo(app).post("/sesion", content=cuerpo, headers={"content-type": "application/json"}),
          422, "pedido_mal_formado")


# --- El tope de intentos ---


def test_tope_por_correo(app) -> None:
    ingresar(app)
    reloj = app.state.cuentas.reloj = Reloj()
    c = nuevo(app)
    for _ in range(POR_CORREO):
        error(entrar(c, contrasena=OTRA), 401, "credenciales_invalidas")
    r = entrar(c)  # la correcta tampoco entra
    error(r, 429, "demasiados_intentos")
    assert r.headers["retry-after"] == str(VENTANA) == str(r.json()["segundos"])
    error(entrar(c, f" {ADMIN.upper()}"), 429, "demasiados_intentos")
    reloj.t += VENTANA - 1
    error(entrar(c), 429, "demasiados_intentos")
    reloj.t += 1
    assert entrar(c).status_code == 200


def test_entrar_borra_los_fallos_del_correo(app) -> None:
    ingresar(app)
    c = nuevo(app)
    for _ in range(3):
        for _ in range(POR_CORREO - 1):
            error(entrar(c, contrasena=OTRA), 401, "credenciales_invalidas")
        assert entrar(c).status_code == 200


def test_tope_por_origen(app) -> None:
    """Muchos correos desde el mismo origen, que en el servidor lo dice el túnel."""
    ingresar(app)
    c = nuevo(app)
    for i in range(POR_ORIGEN):
        error(entrar(c, f"n{i}@ejemplo.invalid", **{"cf-connecting-ip": "192.0.2.1"}), 401, "credenciales_invalidas")
    error(entrar(c, **{"cf-connecting-ip": "192.0.2.1"}), 429, "demasiados_intentos")
    assert entrar(c, **{"cf-connecting-ip": "192.0.2.2"}).status_code == 200


def test_una_red_ipv6_es_un_solo_origen(app) -> None:
    """Quien tiene una IPv6 dispone de toda su red /64: rotar la dirección no puede saltarse el tope."""
    ingresar(app)
    c = nuevo(app)
    for i in range(POR_ORIGEN):
        error(entrar(c, f"n{i}@ejemplo.invalid", **{"cf-connecting-ip": f"2001:db8::{i:x}"}), 401, "credenciales_invalidas")
    error(entrar(c, **{"cf-connecting-ip": "2001:db8::ffff:1"}), 429, "demasiados_intentos")
    for otro in ("2001:db8:0:1::1", "::ffff:192.0.2.1", "192.0.2.2", "no-es-una-direccion"):
        assert entrar(c, **{"cf-connecting-ip": otro}).status_code == 200, otro


def test_pasado_el_tope_no_se_calcula_el_hash(app, monkeypatch) -> None:
    c = nuevo(app)
    for _ in range(POR_CORREO):
        entrar(c)
    monkeypatch.setattr(contrasenas, "coincide", lambda *_: pytest.fail("se calculó"))
    error(entrar(c), 429, "demasiados_intentos")


# --- La propia contraseña ---


def test_cambiar_la_propia_cierra_las_demas_sesiones(app) -> None:
    c, otro = ingresar(app), ingresar(app)
    cambio = {"contrasenaActual": CLAVE, "contrasenaNueva": OTRA}
    error(c.put("/sesion/contrasena", json={**cambio, "contrasenaActual": "no-es-la-actual"}),
          422, "contrasena_actual_incorrecta")
    error(c.put("/sesion/contrasena", json={**cambio, "contrasenaNueva": CLAVE}), 422, "contrasena_igual")
    error(c.put("/sesion/contrasena", json={**cambio, "contrasenaNueva": "corta"}), 422, "contrasena_invalida")
    assert otro.get("/sesion").status_code == 200  # ninguno de los errores cerró nada
    assert c.put("/sesion/contrasena", json=cambio).status_code == 200
    assert c.get("/cuentas").status_code == 200
    error(otro.get("/sesion"), 401, "sin_sesion")
    error(entrar(otro), 401, "credenciales_invalidas")
    assert entrar(otro, contrasena=OTRA).status_code == 200


def test_la_actual_tambien_tiene_tope(app) -> None:
    """Con una sesión robada no se puede ir probando la contraseña."""
    c = ingresar(app)
    for _ in range(POR_CORREO):
        c.put("/sesion/contrasena", json={"contrasenaActual": "no-es-la-actual", "contrasenaNueva": OTRA})
    error(c.put("/sesion/contrasena", json={"contrasenaActual": CLAVE, "contrasenaNueva": OTRA}),
          429, "demasiados_intentos")


def test_hay_que_cambiar_la_contrasena_inicial(app) -> None:
    app.state.cuentas.crear(ADMIN, "administrador", CLAVE)
    c = nuevo(app)
    assert entrar(c).json()["debeCambiarContrasena"] is True
    assert c.get("/sesion").status_code == 200
    for metodo, ruta in (("GET", "/escenarios/1"), ("GET", "/cuentas"), ("POST", "/importar")):
        error(c.request(metodo, ruta), 403, "debe_cambiar_contrasena")
    r = c.put("/sesion/contrasena", json={"contrasenaActual": CLAVE, "contrasenaNueva": OTRA})
    assert r.status_code == 200 and r.json()["debeCambiarContrasena"] is False
    assert c.get("/cuentas").status_code == 200


# --- La contraseña guardada ---


def test_el_hash_con_el_costo_real(monkeypatch) -> None:
    monkeypatch.setattr(contrasenas, "COSTO", (2**14, 8, 1))
    uno, dos = contrasenas.cifrar("ñandú inventado"), contrasenas.cifrar("ñandú inventado")
    assert uno != dos and uno.startswith("scrypt$16384$8$1$") and "inventado" not in uno
    assert contrasenas.coincide("n\u0303andu\u0301 inventado", uno)  # la misma, escrita en Mac
    assert not contrasenas.coincide("nandu inventado", uno) and not contrasenas.coincide("x", None)


def test_nada_secreto_sale_ni_queda_en_el_registro(app, tmp_path, caplog) -> None:
    with caplog.at_level(logging.DEBUG):
        c = ingresar(app)
        textos = [entrar(c).text, entrar(c, contrasena=OTRA).text]
        r = c.post("/cuentas", json={"correo": LECTOR, "tipo": "lector", "contrasena": OTRA})
        textos += [r.text, c.get("/cuentas").text, c.get("/sesion").text,
                   c.put(f"/cuentas/{r.json()['id']}/contrasena", json={"contrasena": OTRA}).text,
                   c.post("/cuentas", json={"correo": LECTOR, "tipo": "x", "contrasena": OTRA, "de_mas": 1}).text,
                   c.put("/sesion/contrasena", json={"contrasenaActual": CLAVE, "contrasenaNueva": OTRA}).text]
    with app.state.cuentas.base.leer() as con:
        hashes = [f[0] for f in con.execute("SELECT contrasena FROM cuentas")]
        guardados = [f[0] for f in con.execute("SELECT token FROM sesiones")]
    assert len(hashes) == 2
    for secreto in (CLAVE, OTRA, "scrypt", c.cookies[COOKIE], *hashes, *guardados):
        assert secreto not in "".join(textos) and secreto not in caplog.text
    en_disco = b"".join(p.read_bytes() for p in (tmp_path / "bd").iterdir())
    for secreto in (CLAVE, OTRA, c.cookies[COOKIE]):
        assert secreto.encode() not in en_disco


# --- La excepción de la clave protegida ---

MOVER = {"tipo": "mover", "paralelo": "CCC3003-01", "bloqueDesde": 1, "destino": 24, "salaDestino": 14}
# Con esto responden 200 las consultas que piden parámetros; las demás los ignoran.
CONSULTA = {"paralelo": "AAA1001-01", "bloque": 0, "columna": 3, "asignaturas": ["AAA1001", "BBB2002"], "asignatura": "AAA1001",
            "a": "AAA1001-01", "b": "BBB2002-01"}


def test_un_administrador_autoriza_la_excepcion(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    predecir(c, url, 1)

    def cambiar(**cambio):
        return c.post(f"{url}/cambios", json={"version": 2, "cambio": {**MOVER, **cambio}})

    error(cambiar(), 422, "clave_protegida")
    for mala in ({"autorizadoPor": "ANA"}, {"fecha": "2026-01-01"}, {"motivo": 5}, {"motivo": "x" * 501}):
        error(cambiar(excepcion=mala), 422, "pedido_mal_formado")
    r = cambiar(excepcion={"motivo": "Única sala libre"})
    assert r.status_code == 200 and r.json()["version"] == 3, r.text
    (cambio,) = _guardado(tmp_path, url)["edicion"]["pendientes"]
    x = cambio["excepcion"]
    assert (x["regla"], x["bloque"], x["autorizadoPor"], x["motivo"]) == \
        ("clave_protegida", 24, ADMIN, "Única sala libre")
    assert x["fecha"] and r.json()["edicion"]["pendientes"] == [cambio]
    assert c.get(f"{url}/exportar").json()["cambios"]["excepciones"] == 1
    assert c.post(f"{url}/deshacer", json={"version": 3}).status_code == 200
    assert _guardado(tmp_path, url)["edicion"]["pendientes"] == []


def _tabla_excepciones(c, url, formato):
    r = c.post(f"{url}/exportar", json={"tablas": ["excepciones"], "formato": formato})
    assert r.status_code == 200, r.text
    if formato == "csv":
        return r.content.decode("utf-8-sig")
    libro = load_workbook(io.BytesIO(r.content))
    return "\n".join(str(v) for hoja in libro for fila in hoja.iter_rows(values_only=True) for v in fila)


def test_solo_un_administrador_ve_quien_autorizo(tmp_path) -> None:
    """V-15 (Ignacio, 2026-12-22): se registra a la persona y el lector no la ve, tampoco en lo exportado."""
    ana = cliente(tmp_path)
    url = crear_b(ana)
    predecir(ana, url, 1)
    r = ana.post(f"{url}/cambios", json={"version": 2, "cambio": {**MOVER, "excepcion": {"motivo": "Única"}}})
    assert r.status_code == 200, r.text
    otro = ingresar(ana.app, "administrador", "otra@ejemplo.invalid")
    lector = ingresar(ana.app, "lector")

    def autorizo(c):
        return c.get(url).json()["edicion"]["pendientes"][0]["excepcion"]["autorizadoPor"]

    assert autorizo(ana) == autorizo(otro) == ADMIN and autorizo(lector) == "Administrador"
    # Las demás respuestas con los cambios aplicados también la traen: un administrador la ve siempre igual.
    for metodo, ruta, cuerpo in (("PATCH", "configuracion", {"version": 3, "usarBusquedaLocal": False}),
                                 ("POST", "fotografia", {"version": 4}), ("POST", "deshacer", {"version": 5}),
                                 ("POST", "prediccion", {"version": 6})):
        r = otro.request(metodo, f"{url}/{ruta}", json=cuerpo)
        assert r.status_code == 200 and ADMIN in r.text, r.text
    for formato in ("csv", "xlsx"):
        assert ADMIN in _tabla_excepciones(otro, url, formato)
        visto = _tabla_excepciones(lector, url, formato)
        assert ADMIN not in visto and "Administrador" in visto and "Única" in visto
    todas_las_tablas = [t["tabla"] for t in lector.get(f"{url}/exportar").json()["tablas"] if t["disponible"]]
    r = lector.post(f"{url}/exportar", json={"tablas": todas_las_tablas})
    assert r.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        assert not any(ADMIN.encode() in z.read(n) for n in z.namelist())
    # Ninguna consulta del lector la trae: una ruta nueva entra sola en este recorrido.
    lecturas = [r for m, r in todas(ana.app) if m == "GET" and r.startswith("/escenarios/1")]
    assert len(lecturas) > 10
    for ruta in lecturas:
        r = lector.get(ruta.replace("/escenarios/1", url), params=CONSULTA)
        assert r.status_code == 200 or ruta.endswith("/malla"), (ruta, r.text)  # B no tiene choques de malla
        assert ADMIN not in r.text, ruta
    for ruta, cuerpo in (("choques", {}), ("analisis", {"paralelo": "CCC3003-01"})):
        r = lector.post(f"{url}/{ruta}", json=cuerpo)
        assert r.status_code == 200 and ADMIN not in r.text, r.text
    assert ADMIN in str(_guardado(tmp_path, url)["edicion"]["pendientes"])


def test_una_excepcion_guardada_antes_del_ajuste_se_ve_igual(tmp_path) -> None:
    """Las de antes de V-15 guardaron el rol: se leen y se exportan sin error, para los dos tipos de cuenta."""
    c = cliente(tmp_path)
    url = crear_b(c)
    predecir(c, url, 1)
    assert c.post(f"{url}/cambios", json={"version": 2, "cambio": {**MOVER, "excepcion": {}}}).status_code == 200
    archivo = next(tmp_path.glob("*.json"))
    archivo.write_text(archivo.read_text(encoding="utf-8").replace(ADMIN, "Administrador"), encoding="utf-8")
    app = cliente(tmp_path).app  # otra aplicación: lee el archivo de nuevo
    for tipo in ("administrador", "lector"):
        quien = ingresar(app, tipo)
        (cambio,) = quien.get(url).json()["edicion"]["pendientes"]
        assert cambio["excepcion"]["autorizadoPor"] == "Administrador"
        assert "Administrador" in _tabla_excepciones(quien, url, "csv")


def test_la_excepcion_no_levanta_un_profesor_ocupado(tmp_path) -> None:
    """En Ju 7-8, protegido, EVA ya hace clases: ni un administrador con excepción mueve ahí otra suya."""
    c = cliente(tmp_path)
    url = crear_b(c)
    predecir(c, url, 1)
    assert c.post(f"{url}/cambios", json={"version": 2, "cambio": {**MOVER, "excepcion": {}}}).status_code == 200
    eva = {"tipo": "profesor", "paralelo": "AAA1001-02", "actividad": "CATEDRA", "profesores": ["EVA"]}
    assert c.post(f"{url}/cambios", json={"version": 3, "cambio": eva}).status_code == 200
    otra = {"tipo": "mover", "paralelo": "AAA1001-02", "bloqueDesde": 1, "destino": 24, "salaDestino": 4}
    r = c.post(f"{url}/cambios", json={"version": 4, "cambio": {**otra, "excepcion": {"motivo": "x"}}})
    assert r.status_code == 422 and "EVA ya hace clases" in r.json()["mensaje"], r.text
    assert len(_guardado(tmp_path, url)["edicion"]["pendientes"]) == 2


def test_una_excepcion_que_no_hace_falta_no_se_registra(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear_b(c)
    predecir(c, url, 1)
    r = c.post(f"{url}/cambios", json={"version": 2, "cambio": {**MOVER, "destino": 14, "excepcion": {}}})
    assert r.status_code == 200, r.text
    assert "excepcion" not in _guardado(tmp_path, url)["edicion"]["pendientes"][0]


def _guardado(carpeta, url):
    return json.loads((carpeta / (url.rsplit("/", 1)[1] + ".json")).read_text(encoding="utf-8"))
