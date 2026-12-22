"""Administrar cuentas, ``app.db`` y el comando del servidor (Sesión 13d, specs/ingreso/SPEC.md)."""

from __future__ import annotations

import getpass
import sqlite3
import stat
from concurrent.futures import ThreadPoolExecutor

import pytest

from apoyo_escenario import CLAVE, ingresar
from app.carpetas import REPOSITORIO
from app.cuentas import __main__ as comando
from app.cuentas.modelo import ErrorCuenta
from app.cuentas.servicio import Cuentas
from app.main import crear_app
from test_ingreso import ADMIN, LECTOR, OTRA, entrar, error, nuevo


@pytest.fixture
def app(tmp_path):
    return crear_app(tmp_path / "escenarios", tmp_path / "bd")


@pytest.fixture
def admin(app):
    return ingresar(app)


def crear(c, correo=LECTOR, tipo="lector", contrasena=OTRA):
    return c.post("/cuentas", json={"correo": correo, "tipo": tipo, "contrasena": contrasena})


def test_crear_y_listar(app, admin) -> None:
    r = crear(admin, "  Lector@Ejemplo.invalid ")
    assert r.status_code == 201
    cuenta = r.json()
    assert (cuenta["correo"], cuenta["tipo"], cuenta["activa"], cuenta["debeCambiarContrasena"]) == \
        (LECTOR, "lector", True, True)
    lista = admin.get("/cuentas").json()["cuentas"]
    assert [x["correo"] for x in lista] == [ADMIN, LECTOR] and lista[1] == cuenta
    assert set(cuenta) == {"id", "correo", "tipo", "activa", "debeCambiarContrasena", "creada"}
    assert entrar(nuevo(app), LECTOR, OTRA).status_code == 200


def test_crear_con_errores(admin) -> None:
    assert crear(admin).status_code == 201
    error(crear(admin, LECTOR.upper()), 409, "correo_repetido")
    for malo in ("", "sin-arroba", "a@b", "a b@ejemplo.invalid", "a@@ejemplo.invalid", "a" * 250 + "@ejemplo.invalid"):
        error(crear(admin, malo), 422, "correo_invalido")
    for mala in ("", "123456789", "x" * 201):
        error(crear(admin, "otro@ejemplo.invalid", contrasena=mala), 422, "contrasena_invalida")
    error(crear(admin, tipo="coordinacion"), 422, "pedido_mal_formado")
    assert len(admin.get("/cuentas").json()["cuentas"]) == 2


def test_cambiar_el_tipo_rige_de_inmediato(app, admin) -> None:
    lector = ingresar(app, "lector")
    ide = next(x["id"] for x in admin.get("/cuentas").json()["cuentas"] if x["correo"] == LECTOR)
    error(lector.get("/cuentas"), 403, "sin_permiso")
    assert admin.patch(f"/cuentas/{ide}", json={"tipo": "administrador"}).json()["tipo"] == "administrador"
    assert lector.get("/cuentas").status_code == 200
    assert lector.patch(f"/cuentas/{ide}", json={"tipo": "lector"}).status_code == 200
    error(lector.get("/cuentas"), 403, "sin_permiso")


def test_desactivar_y_contrasena_nueva_cierran_las_sesiones(app, admin) -> None:
    lector = ingresar(app, "lector")
    ide = next(x["id"] for x in admin.get("/cuentas").json()["cuentas"] if x["correo"] == LECTOR)
    assert admin.patch(f"/cuentas/{ide}", json={"activa": False}).json()["activa"] is False
    error(lector.get("/sesion"), 401, "sin_sesion")
    error(entrar(lector, LECTOR), 401, "credenciales_invalidas")
    assert admin.patch(f"/cuentas/{ide}", json={"activa": True}).status_code == 200
    error(lector.get("/sesion"), 401, "sin_sesion")  # la sesión de antes no revive
    assert entrar(lector, LECTOR).status_code == 200
    r = admin.put(f"/cuentas/{ide}/contrasena", json={"contrasena": OTRA})
    assert r.status_code == 200 and r.json()["debeCambiarContrasena"] is True
    error(lector.get("/sesion"), 401, "sin_sesion")
    assert entrar(lector, LECTOR, OTRA).json()["debeCambiarContrasena"] is True


def test_cuenta_que_no_existe_y_pedidos_mal_formados(admin) -> None:
    error(admin.patch("/cuentas/99", json={"activa": False}), 404, "cuenta_no_encontrada")
    error(admin.put("/cuentas/99/contrasena", json={"contrasena": OTRA}), 404, "cuenta_no_encontrada")
    for ruta, cuerpo in (("/cuentas/1", {}), ("/cuentas/1", {"activa": 0}), ("/cuentas/1", {"correo": LECTOR}),
                         ("/cuentas/x", {"activa": True}), (f"/cuentas/{10**30}", {"activa": True})):
        error(admin.patch(ruta, json=cuerpo), 422, "pedido_mal_formado")


def test_el_ultimo_administrador(app, admin) -> None:
    ide = admin.get("/cuentas").json()["cuentas"][0]["id"]
    crear(admin)  # un lector no cuenta
    for cambio in ({"activa": False}, {"tipo": "lector"}, {"tipo": "lector", "activa": False}):
        error(admin.patch(f"/cuentas/{ide}", json=cambio), 409, "ultimo_administrador")
    assert admin.get("/sesion").json()["tipo"] == "administrador"  # no cambió nada, ni se cerró la sesión
    segundo = crear(admin, "segundo@ejemplo.invalid", "administrador").json()["id"]
    assert admin.patch(f"/cuentas/{segundo}", json={"activa": False}).status_code == 200
    error(admin.patch(f"/cuentas/{ide}", json={"activa": False}), 409, "ultimo_administrador")  # uno inactivo no cuenta
    assert admin.patch(f"/cuentas/{segundo}", json={"activa": True}).status_code == 200
    assert admin.patch(f"/cuentas/{ide}", json={"tipo": "lector"}).status_code == 200


def test_dos_administradores_a_la_vez(tmp_path) -> None:
    """Cada uno con su propia ``Cuentas``, como el servidor y el comando: el candado no se comparte."""
    a, b = Cuentas(tmp_path / "bd"), Cuentas(tmp_path / "bd")
    for vuelta in range(5):
        ids = [a.crear(f"{x}{vuelta}@ejemplo.invalid", "administrador", CLAVE).id for x in "ab"]
        for c in a.listar():
            if c.id not in ids:
                a.cambiar(c.id, activa=False)

        def desactivar(par):
            try:
                return par[0].cambiar(par[1], activa=False).activa
            except ErrorCuenta as e:
                return e.cuerpo["codigo"]

        with ThreadPoolExecutor(2) as hilos:
            assert sorted(map(str, hilos.map(desactivar, zip((a, b), ids)))) == ["False", "ultimo_administrador"]


# --- app.db ---


@pytest.mark.parametrize("carpeta", [REPOSITORIO, REPOSITORIO / "backend" / "bases"])
def test_la_base_no_va_en_el_repositorio(carpeta) -> None:
    with pytest.raises(ValueError, match="BD_RUTA .* dentro del repositorio"):
        crear_app(None, carpeta)
    assert not (carpeta / "app.db").exists()


def test_la_base_solo_la_lee_su_usuario(tmp_path) -> None:
    Cuentas(tmp_path / "bd").crear(ADMIN, "administrador", CLAVE)
    assert stat.S_IMODE((tmp_path / "bd").stat().st_mode) == 0o700
    assert stat.S_IMODE((tmp_path / "bd" / "app.db").stat().st_mode) == 0o600


def test_si_la_base_no_se_lee_no_se_deja_pasar(app, admin, tmp_path, caplog) -> None:
    for resto in (tmp_path / "bd").iterdir():
        resto.unlink()
    error(admin.get("/cuentas"), 500, "cuentas_ilegibles")
    error(entrar(admin), 500, "cuentas_ilegibles")
    assert not (tmp_path / "bd" / "app.db").exists()  # no se creó otra, vacía
    assert ADMIN not in caplog.text and CLAVE not in caplog.text


def test_una_base_mas_nueva_no_arranca(tmp_path) -> None:
    Cuentas(tmp_path / "bd")
    con = sqlite3.connect(tmp_path / "bd" / "app.db")
    con.execute("PRAGMA user_version=99")
    con.close()
    with pytest.raises(ValueError, match="más nueva"):
        Cuentas(tmp_path / "bd")


# --- El comando ---


def correr(monkeypatch, carpeta, respuestas, claves) -> int:
    respuestas, claves = iter(respuestas), iter(claves)
    monkeypatch.setenv("BD_RUTA", str(carpeta))
    monkeypatch.setattr("sys.argv", ["app.cuentas"])
    monkeypatch.setattr("builtins.input", lambda _: next(respuestas))
    monkeypatch.setattr(getpass, "getpass", lambda _: next(claves))
    return comando.main()


def test_el_comando_crea_la_primera_cuenta(monkeypatch, tmp_path, capsys) -> None:
    bd = tmp_path / "bd"
    assert correr(monkeypatch, bd, [ADMIN], [CLAVE, OTRA]) == 1 and Cuentas(bd).listar() == []
    assert correr(monkeypatch, bd, [ADMIN], ["corta"]) == 1 and Cuentas(bd).listar() == []
    assert correr(monkeypatch, bd, [ADMIN], [CLAVE, CLAVE]) == 0
    (cuenta,) = Cuentas(bd).listar()
    assert (cuenta.correo, cuenta.tipo, cuenta.activa, cuenta.debe_cambiar) == (ADMIN, "administrador", True, False)
    salida = capsys.readouterr()
    assert CLAVE not in salida.out + salida.err


def test_el_comando_recupera_el_acceso(monkeypatch, tmp_path) -> None:
    bd = tmp_path / "bd"
    cuentas = Cuentas(bd)
    ide = cuentas.crear(LECTOR, "lector", CLAVE).id
    cuentas.cambiar(ide, activa=False)
    assert correr(monkeypatch, bd, [LECTOR, "no"], []) == 1 and not cuentas.listar()[0].activa
    assert correr(monkeypatch, bd, [LECTOR, "sí"], [OTRA, OTRA]) == 0
    cuenta, _ = cuentas.ingresar(LECTOR, OTRA, "prueba")
    assert cuenta.es_administrador and cuenta.activa and not cuenta.debe_cambiar


def test_el_comando_no_acepta_argumentos_ni_falta_de_bd_ruta(monkeypatch, capsys) -> None:
    monkeypatch.setattr("sys.argv", ["app.cuentas", CLAVE])
    assert comando.main() == 2
    monkeypatch.setattr("sys.argv", ["app.cuentas"])
    monkeypatch.delenv("BD_RUTA", raising=False)
    assert comando.main() == 2
    assert CLAVE not in capsys.readouterr().err
