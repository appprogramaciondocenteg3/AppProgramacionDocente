"""El sitio completo de un solo proceso (Sesión Despliegue, specs/despliegue/SPEC.md)."""

import pytest
from starlette.testclient import TestClient

from apoyo_escenario import CLAVE
from app.cuentas.servicio import Cuentas
from app.sitio import crear_sitio


@pytest.fixture
def interfaz(tmp_path):
    carpeta = tmp_path / "browser"
    carpeta.mkdir()
    (carpeta / "index.html").write_text("<app-root></app-root>", encoding="utf-8")
    (carpeta / "main-ABC123.js").write_text("console.log(1)", encoding="utf-8")
    return carpeta


def test_la_api_va_en_api_sin_el_prefijo(interfaz):
    cliente = TestClient(crear_sitio(interfaz))
    assert cliente.get("/api/salud").json() == {"estado": "ok"}


def test_la_interfaz_va_en_la_raiz_y_su_index_no_queda_en_cache(interfaz):
    cliente = TestClient(crear_sitio(interfaz))
    raiz = cliente.get("/")
    assert raiz.status_code == 200 and "app-root" in raiz.text
    assert raiz.headers["cache-control"] == "no-cache"
    archivo = cliente.get("/main-ABC123.js")
    assert archivo.status_code == 200 and "cache-control" not in archivo.headers


def test_una_ruta_de_angular_recibe_index(interfaz):
    cliente = TestClient(crear_sitio(interfaz))
    respuesta = cliente.get("/diagnosticos/choques")
    assert respuesta.status_code == 200 and "app-root" in respuesta.text


def test_un_archivo_que_no_existe_da_404(interfaz):
    cliente = TestClient(crear_sitio(interfaz))
    assert cliente.get("/no-existe.js").status_code == 404


def _con_sesion(interfaz, bd, **opciones):
    """El sitio con un administrador ya dentro."""
    Cuentas(bd).crear("admin@ejemplo.invalid", "administrador", CLAVE, debe_cambiar=False)
    cliente = TestClient(crear_sitio(interfaz, carpeta_bd=bd, **opciones), base_url="https://testserver")
    ingreso = {"correo": "admin@ejemplo.invalid", "contrasena": CLAVE}
    assert cliente.post("/api/sesion", json=ingreso).status_code == 200
    return cliente


def test_sin_escenarios_dir_los_escenarios_responden_503(interfaz, tmp_path):
    respuesta = _con_sesion(interfaz, tmp_path / "bd").get("/api/escenarios/abc")
    assert respuesta.status_code == 503 and respuesta.json()["codigo"] == "sin_carpeta"


def test_la_interfaz_se_ve_sin_sesion_y_la_api_no(interfaz, tmp_path):
    """La pantalla de ingreso tiene que cargar; los permisos valen igual con el prefijo ``/api``."""
    cliente = _con_sesion(interfaz, tmp_path / "bd")
    assert cliente.get("/api/cuentas").status_code == 200
    cliente.cookies.clear()
    assert cliente.get("/").status_code == 200 and cliente.get("/horario").status_code == 200
    for ruta in ("/api/cuentas", "/api/escenarios/abc", "/api/docs", "/api/openapi.json", "/api//salud"):
        assert cliente.get(ruta).status_code == 401, ruta


def test_sin_bd_ruta_no_queda_abierto(interfaz):
    cliente = TestClient(crear_sitio(interfaz))
    for respuesta in (cliente.get("/api/escenarios/abc"), cliente.post("/api/importar"), cliente.post("/api/sesion")):
        assert respuesta.status_code == 503 and respuesta.json()["codigo"] == "sin_base"


def test_sin_interfaz_compilada_no_arranca(tmp_path):
    with pytest.raises(ValueError, match="INTERFAZ_DIR"):
        crear_sitio(tmp_path)
    with pytest.raises(ValueError):
        crear_sitio(None)


def test_un_cuerpo_demasiado_grande_se_corta_antes_de_leerlo(interfaz):
    cliente = TestClient(crear_sitio(interfaz, tope=1000))
    respuesta = cliente.post("/api/importar", files={"archivo": ("p.xlsx", b"x" * 2000)})
    assert respuesta.status_code == 413
    assert cliente.post("/api/importar", content=b"", headers={"content-length": "abc"}).status_code == 413


def test_un_cuerpo_sin_largo_que_pasa_el_tope_no_llega_entero(interfaz, tmp_path):
    cliente = _con_sesion(interfaz, tmp_path / "bd", tope=1000)

    def trozos():
        for _ in range(5):
            yield b"x" * 500

    respuesta = cliente.post("/api/importar", content=trozos(),
                             headers={"content-type": "multipart/form-data; boundary=zz"})
    assert respuesta.status_code not in (200, 401)
