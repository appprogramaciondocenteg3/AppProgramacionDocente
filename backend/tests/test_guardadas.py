"""Las consultas guardadas: de quién son, quién las ve y quién las cambia (Sesión BD4, specs/consultas-guardadas/SPEC.md)."""

from __future__ import annotations

import sqlite3
import threading

import pytest

from apoyo_escenario import CLAVE, carpeta_bd, ingresar
from apoyo_guardadas import BASE, IGNACIO, SQL, acciones, borrar, cambiar, correr, dar, en_app_db, error, guardar, m, nombres  # noqa: F401 — ``m`` es la fixture
from app.cuentas import __main__ as comando
from app.cuentas.modelo import ErrorCuenta
from app.cuentas.servicio import Cuentas
from app.main import crear_app
from test_escenarios_lista import cortar_app


# --- Guardar, abrir y listar ---


def test_guardar_y_abrir(m) -> None:
    g = guardar(m.ana, "  Por periodo ")
    assert g.pop("creada") == g.pop("actualizada")
    assert g == {"id": 1, "nombre": "Por periodo", "version": 1, "sql": SQL,
                 "dueno": {"id": m.id["ana"], "correo": "ana@ejemplo.invalid", "activa": True}, "esMia": True,
                 "puede": {"editar": True, "borrar": True, "compartir": False},
                 "actualizadaPor": "ana@ejemplo.invalid", "accesos": []}
    abierta = m.ana.get(f"{BASE}/1").json()
    (listada,) = m.ana.get(BASE).json()["guardadas"]
    assert abierta.pop("sql") == SQL and listada == abierta
    assert m.ana.get(BASE).json()["principal"] == IGNACIO


def test_la_lista_va_por_nombre_y_se_pueden_repetir(m) -> None:
    for nombre in ("beta", "Alfa", "beta", "Zeta"):
        guardar(m.ana, nombre)
    vistas = m.ana.get(BASE).json()["guardadas"]
    assert [(g["nombre"], g["id"]) for g in vistas] == [("Alfa", 2), ("beta", 1), ("beta", 3), ("Zeta", 4)]


def test_cambiar(m) -> None:
    g = guardar(m.ana)
    r = cambiar(m.ana, g, nombre="Otro nombre")
    assert r.status_code == 200 and (r.json()["nombre"], r.json()["sql"], r.json()["version"]) == ("Otro nombre", SQL, 2)
    r = cambiar(m.ignacio, g, 2, sql="SELECT 1")
    assert (r.json()["nombre"], r.json()["sql"], r.json()["version"]) == ("Otro nombre", "SELECT 1", 3)
    assert r.json()["actualizadaPor"] == IGNACIO and r.json()["dueno"]["id"] == m.id["ana"]


def test_dos_personas_no_se_pisan(m) -> None:
    g = guardar(m.ana)
    assert cambiar(m.ignacio, g, sql="SELECT 2").status_code == 200
    error(cambiar(m.ana, g, sql="SELECT 3"), 409, "version_desactualizada")
    error(borrar(m.ana, g), 409, "version_desactualizada")
    assert m.ana.get(f"{BASE}/1").json()["sql"] == "SELECT 2"


@pytest.mark.parametrize(("nombre", "sql", "codigo"), [
    ("", SQL, "nombre_invalido"), (" \t", SQL, "nombre_invalido"), ("a" * 101, SQL, "nombre_invalido"),
    ("dos\nlíneas", SQL, "nombre_invalido"), ("a\u2028b", SQL, "nombre_invalido"),
    ("n", " \n", "sql_vacio"), ("n", "a" * 20_001, "sql_demasiado_largo"),
])
def test_lo_que_no_se_guarda(m, nombre, sql, codigo) -> None:
    error(m.ana.post(BASE, json={"nombre": nombre, "sql": sql}), 422, codigo)
    g = guardar(m.ana)
    error(cambiar(m.ana, g, nombre=nombre, sql=sql), 422, codigo)
    assert m.ana.get(f"{BASE}/{g['id']}").json()["version"] == 1


def test_medio_caracter_y_pedidos_mal_formados(m) -> None:
    def crudo(cuerpo: bytes):
        return m.ana.post(BASE, content=cuerpo, headers={"content-type": "application/json"})

    error(crudo(b'{"nombre": "n", "sql": "SELECT \\ud800"}'), 422, "sql_invalido")
    error(crudo(b'{"nombre": "\\ud800", "sql": "SELECT 1"}'), 422, "nombre_invalido")
    g = guardar(m.ana, "a" * 100, "a" * 20_000)
    error(m.ana.post(BASE, json={"nombre": "n", "sql": SQL, "dueno": 1}), 422, "pedido_mal_formado")
    error(cambiar(m.ana, g), 422, "pedido_mal_formado")
    error(m.ana.get(f"{BASE}/0"), 422, "pedido_mal_formado")
    error(m.ana.put(f"{BASE}/1/accesos/1", json={"permiso": "borrar"}), 422, "pedido_mal_formado")


# --- Quién ve y quién cambia (sección 2 del SPEC) ---

VE = {"abrir": 200, "correr": 200}
MATRIZ = {
    "ana": {**VE, "cambiar": 200, "dar": 403, "quitar": 403, "borrar": 204},
    "ignacio": {**VE, "cambiar": 200, "dar": 200, "quitar": 200, "borrar": 204},
    "ejecuta": {**VE, "cambiar": 403, "dar": 403, "quitar": 403, "borrar": 403},
    "edita": {**VE, "cambiar": 200, "dar": 403, "quitar": 403, "borrar": 403},
    "otro": dict.fromkeys((*VE, "cambiar", "dar", "quitar", "borrar"), 404),
    "lector": dict.fromkeys((*VE, "cambiar", "dar", "quitar", "borrar"), 403),
}


@pytest.mark.parametrize("papel", MATRIZ)
def test_quien_ve_y_quien_cambia(m, papel) -> None:
    g = guardar(m.ana)
    if papel in ("ejecuta", "edita"):
        assert dar(m, g, "eva", "editar" if papel == "edita" else "ejecutar").status_code == 200
    c = {"ejecuta": m.eva, "edita": m.eva}.get(papel) or getattr(m, papel)
    codigo = {403: "sin_permiso" if papel == "lector" else "guardada_sin_permiso", 404: "guardada_no_encontrada"}
    pedidos = {
        "abrir": lambda: c.get(f"{BASE}/{g['id']}"), "correr": lambda: correr(c, g),
        "cambiar": lambda: cambiar(c, g, nombre="Nuevo"),
        "dar": lambda: dar(m, g, "otro", quien=c),
        "quitar": lambda: c.delete(f"{BASE}/{g['id']}/accesos/{m.id['otro']}"),
        "borrar": lambda: borrar(c, g, 2 if MATRIZ[papel]["cambiar"] == 200 else 1),
    }
    vista = c.get(f"{BASE}/{g['id']}").json()
    for que, estado in MATRIZ[papel].items():
        r = pedidos[que]()
        assert r.status_code == estado, (que, r.text)
        if estado in codigo:
            error(r, estado, codigo[estado])
    if MATRIZ[papel]["abrir"] == 200:  # lo que se le ofrece es lo que la API deja
        assert vista["puede"] == {"editar": MATRIZ[papel]["cambiar"] == 200, "borrar": MATRIZ[papel]["borrar"] == 204,
                                  "compartir": MATRIZ[papel]["dar"] == 200}
        assert (vista["accesos"] is None) == (papel in ("ejecuta", "edita"))


def test_cada_uno_ve_solo_las_suyas(m) -> None:
    de_ana, _, _ = guardar(m.ana, "de Ana"), guardar(m.eva, "de Eva"), guardar(m.ignacio, "de Ignacio")
    assert [nombres(c) for c in (m.ana, m.eva, m.otro)] == [["de Ana"], ["de Eva"], []]
    assert nombres(m.ignacio) == ["de Ana", "de Eva", "de Ignacio"]
    dar(m, de_ana, "eva")
    assert nombres(m.eva) == ["de Ana", "de Eva"] and nombres(m.otro) == []
    error(m.lector.get(BASE), 403, "sin_permiso")
    error(m.lector.post(BASE, json={"nombre": "n", "sql": SQL}), 403, "sin_permiso")
    ajena, no_existe = m.otro.get(f"{BASE}/1"), m.otro.get(f"{BASE}/99")
    assert ajena.status_code == no_existe.status_code == 404 and ajena.json() == no_existe.json()


# --- Compartir ---


def test_dar_cambiar_y_quitar_acceso(m) -> None:
    g = guardar(m.ana)
    r = dar(m, g, "eva")
    assert r.json()["version"] == 1 and r.json()["accesos"] == [
        {"cuenta": m.id["eva"], "correo": "eva@ejemplo.invalid", "permiso": "ejecutar", "vigente": True}]
    assert dar(m, g, "eva").status_code == 200  # repetirlo no se anota
    assert dar(m, g, "eva", "editar").json()["accesos"][0]["permiso"] == "editar"
    assert m.ana.get(f"{BASE}/1").json()["accesos"][0]["permiso"] == "editar"
    ruta = f"{BASE}/1/accesos/{m.id['eva']}"
    assert m.ignacio.delete(ruta).json()["accesos"] == []
    error(m.eva.get(f"{BASE}/1"), 404, "guardada_no_encontrada")
    error(m.ignacio.delete(ruta), 404, "acceso_no_encontrado")
    eva = "eva@ejemplo.invalid"
    assert acciones(m) == [("ignacio", "quitar_acceso", 1, eva), ("ignacio", "compartir_editar", 1, eva),
                           ("ignacio", "compartir_ejecutar", 1, eva)]


def test_con_quien_no_se_comparte(m) -> None:
    g = guardar(m.ana)
    error(dar(m, g, "lector"), 422, "cuenta_de_lector")
    error(dar(m, g, "ana"), 422, "acceso_innecesario")
    error(dar(m, g, "ignacio"), 422, "acceso_innecesario")
    error(m.ignacio.put(f"{BASE}/1/accesos/99", json={"permiso": "editar"}), 404, "cuenta_no_encontrada")
    m.cuentas.cambiar(m.id["eva"], activa=False)
    error(dar(m, g, "eva"), 422, "cuenta_inactiva")
    assert acciones(m) == [] and en_app_db(m, "SELECT * FROM guardadas_accesos") == []


def test_quien_pasa_a_lector_pierde_el_acceso_de_inmediato(m) -> None:
    g = guardar(m.ana)
    dar(m, g, "eva", "editar")
    m.cuentas.cambiar(m.id["eva"], tipo="lector")
    error(correr(m.eva, g), 403, "sin_permiso")
    assert m.ana.get(f"{BASE}/1").json()["accesos"][0]["vigente"] is False


def test_borrar(m) -> None:
    g = guardar(m.ana)
    dar(m, g, "eva")
    error(borrar(m.ana, g, confirmar="false"), 422, "falta_confirmar")
    r = borrar(m.ana, g)
    assert r.status_code == 204 and r.content == b""
    error(m.eva.get(f"{BASE}/1"), 404, "guardada_no_encontrada")
    assert en_app_db(m, "SELECT * FROM guardadas_accesos") == [] and acciones(m)[0] == ("ana", "borrar_guardada", 1, None)
    assert guardar(m.ana)["id"] == 2  # el número anotado no se vuelve a usar


@pytest.mark.parametrize("orden", ["INSERT INTO acciones", "COMMIT"])
def test_si_no_se_puede_anotar_no_se_hace(m, monkeypatch, orden) -> None:
    g = guardar(m.ana)
    dar(m, g, "eva")
    with monkeypatch.context() as mp:
        cortar_app(mp, orden)
        for r in (borrar(m.ana, g), dar(m, g, "otro"), dar(m, g, "eva", "editar"),
                  m.ignacio.delete(f"{BASE}/1/accesos/{m.id['eva']}")):
            error(r, 500, "cuentas_ilegibles")
    assert [(a["cuenta"], a["permiso"]) for a in m.ana.get(f"{BASE}/1").json()["accesos"]] == [(m.id["eva"], "ejecutar")]
    assert len(acciones(m)) == 1


# --- El administrador principal y las cuentas que se van ---


def test_sin_principal_nadie_comparte(tmp_path) -> None:
    app = crear_app(tmp_path, carpeta_bd(tmp_path))
    ana, eva = (ingresar(app, "administrador", f"{n}@ejemplo.invalid") for n in ("ana", "eva"))
    guardar(ana)
    assert ana.get(BASE).json()["principal"] is None and nombres(eva) == []
    error(ana.put(f"{BASE}/1/accesos/2", json={"permiso": "ejecutar"}), 403, "guardada_sin_permiso")


def test_designar_a_otro_principal(m) -> None:
    g = guardar(m.ana)
    dar(m, g, "eva")
    m.cuentas.designar_principal(" Otro@Ejemplo.invalid ")
    assert nombres(m.otro) == ["Por periodo"] and nombres(m.ignacio) == [] and nombres(m.eva) == ["Por periodo"]


@pytest.mark.parametrize("cambio", [{"activa": False}, {"tipo": "lector"}])
def test_un_principal_que_ya_no_administra(m, cambio) -> None:
    guardar(m.ana)
    m.cuentas.cambiar(m.id["ignacio"], **cambio)
    assert m.ana.get(BASE).json()["principal"] is None
    assert m.ignacio.get(BASE).status_code in (401, 403)


def test_las_consultas_de_una_cuenta_desactivada(m) -> None:
    g = guardar(m.ana)
    dar(m, g, "eva")
    m.cuentas.cambiar(m.id["ana"], activa=False)
    assert m.ana.get(BASE).status_code == 401 and correr(m.eva, g).status_code == 200
    vista = m.ignacio.get(f"{BASE}/1").json()
    assert vista["dueno"]["activa"] is False and vista["puede"]["borrar"]
    assert dar(m, g, "otro").status_code == 200 and nombres(m.otro) == ["Por periodo"]
    m.cuentas.cambiar(m.id["ana"], activa=True)
    assert nombres(ingresar(m.app, "administrador", "ana@ejemplo.invalid")) == ["Por periodo"]
    with m.cuentas.base.leer() as con, pytest.raises(sqlite3.IntegrityError):  # si alguien agrega borrar cuentas
        con.execute("DELETE FROM cuentas WHERE id = ?", (m.id["ana"],))


def test_el_comando_designa_al_principal(monkeypatch, tmp_path, capsys) -> None:
    bd = tmp_path / "bd"
    cuentas = Cuentas(bd)
    ide = cuentas.crear(IGNACIO, "administrador", CLAVE, debe_cambiar=False).id
    cuentas.crear("lector@ejemplo.invalid", "lector", CLAVE)
    monkeypatch.setenv("BD_RUTA", str(bd))

    def pedir(*argumentos: str, correo: str) -> int:
        monkeypatch.setattr("sys.argv", ["app.cuentas", *argumentos])
        monkeypatch.setattr("builtins.input", lambda _: correo)
        return comando.main()

    assert pedir("principal", correo="nadie@ejemplo.invalid") == pedir("principal", correo="lector@ejemplo.invalid") == 1
    assert pedir("principal", CLAVE, correo=IGNACIO) == 2 and CLAVE not in capsys.readouterr().err
    assert pedir("principal", correo=IGNACIO) == 0
    with cuentas.base.leer() as con:
        assert [tuple(f) for f in con.execute("SELECT * FROM cuenta_principal")] == [(1, ide)]
    assert cuentas.ingresar(IGNACIO, CLAVE, "prueba")  # la contraseña es la misma


# --- Revisión independiente (2026-12-24) ---


@pytest.mark.parametrize("nombre", ["\u200b", " \u2060\u200d ", "\ufeff"])
def test_un_nombre_que_no_se_ve_es_vacio(m, nombre) -> None:
    error(m.ana.post(BASE, json={"nombre": nombre, "sql": SQL}), 422, "nombre_invalido")
    error(cambiar(m.ana, guardar(m.ana, "Por egresar 👩\u200d🎓"), nombre=nombre), 422, "nombre_invalido")


@pytest.mark.parametrize(("cambio", "codigo"), [({"activa": False}, "cuenta_inactiva"), ({"tipo": "lector"}, "cuenta_de_lector")])
def test_al_dueno_que_ya_no_administra_no_se_le_dice_que_puede_verla(m, cambio, codigo) -> None:
    g = guardar(m.ana)
    m.cuentas.cambiar(m.id["ana"], **cambio)
    error(dar(m, g, "ana"), 422, codigo)


def test_una_ajena_responde_igual_que_una_que_no_existe(m) -> None:
    g, no_existe = guardar(m.ana), {"id": 99}
    dar(m, g, "eva")
    pedidos = (
        lambda g: m.otro.get(f"{BASE}/{g['id']}"), lambda g: correr(m.otro, g), lambda g: cambiar(m.otro, g, nombre="n"),
        lambda g: cambiar(m.otro, g, 7, nombre="n"), lambda g: borrar(m.otro, g), lambda g: borrar(m.otro, g, 7),
        lambda g: borrar(m.otro, g, confirmar="false"), lambda g: dar(m, g, "eva", quien=m.otro),
        lambda g: dar(m, g, "otro", quien=m.otro), lambda g: dar(m, g, "lector", quien=m.otro),
        lambda g: m.otro.put(f"{BASE}/{g['id']}/accesos/99", json={"permiso": "editar"}),
        lambda g: m.otro.delete(f"{BASE}/{g['id']}/accesos/{m.id['eva']}"),
        lambda g: m.otro.delete(f"{BASE}/{g['id']}/accesos/99"))
    for n, pedir in enumerate(pedidos):
        ajena, ninguna = pedir(g), pedir(no_existe)
        assert (ajena.status_code, ajena.content) == (ninguna.status_code, ninguna.content), n
        assert ajena.status_code in (404, 422), n


def test_cambios_a_la_vez(m) -> None:
    g = guardar(m.ana)
    juntos, estados = threading.Barrier(6), []

    def uno(c, n: int) -> None:
        juntos.wait()
        estados.append(cambiar(c, g, nombre=f"Cambio {n}").status_code)

    hilos = [threading.Thread(target=uno, args=(c, n)) for n, c in enumerate((m.ana, m.ignacio) * 3)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert sorted(estados) == [200] + [409] * 5 and m.ana.get(f"{BASE}/1").json()["version"] == 2


def test_el_acceso_vuelve_con_la_cuenta(m) -> None:
    """Desactivada no entra; al volver, lo recupera (SPEC, sección 4). Y se puede quitar mientras no está."""
    g, otra = guardar(m.ana), guardar(m.ana, "Otra")
    dar(m, g, "eva")
    dar(m, otra, "eva")
    m.cuentas.cambiar(m.id["eva"], activa=False)
    assert correr(m.eva, g).status_code == 401
    assert [a["vigente"] for a in m.ana.get(f"{BASE}/1").json()["accesos"]] == [False]
    assert m.ignacio.delete(f"{BASE}/{otra['id']}/accesos/{m.id['eva']}").status_code == 200
    m.cuentas.cambiar(m.id["eva"], activa=True)
    assert nombres(ingresar(m.app, "administrador", "eva@ejemplo.invalid")) == ["Por periodo"]


def test_dejar_de_ser_principal_devuelve_al_acceso_que_tenia(m) -> None:
    g = guardar(m.ana)
    dar(m, g, "otro")
    m.cuentas.designar_principal("otro@ejemplo.invalid")
    assert m.otro.get(f"{BASE}/1").json()["puede"] == {"editar": True, "borrar": True, "compartir": True}
    m.cuentas.designar_principal(IGNACIO)
    assert m.otro.get(f"{BASE}/1").json()["puede"] == {"editar": False, "borrar": False, "compartir": False}
    error(cambiar(m.otro, g, nombre="n"), 403, "guardada_sin_permiso")
    assert len(en_app_db(m, "SELECT * FROM cuenta_principal")) == 1


@pytest.mark.parametrize("cambio", [{"activa": False}, {"tipo": "lector"}])
def test_no_se_designa_a_quien_no_administra(m, cambio) -> None:
    m.cuentas.cambiar(m.id["otro"], **cambio)
    with pytest.raises(ErrorCuenta) as e:
        m.cuentas.designar_principal("otro@ejemplo.invalid")
    assert e.value.cuerpo["codigo"] == "principal_no_valido"
    assert en_app_db(m, "SELECT cuenta FROM cuenta_principal") == [(m.id["ignacio"],)]


def test_borrar_no_deja_filas_sueltas(m) -> None:
    for g in (guardar(m.ana), guardar(m.ana, "Otra")):
        dar(m, g, "eva")
    assert borrar(m.ignacio, {"id": 1}).status_code == 204
    assert en_app_db(m, "SELECT guardada FROM guardadas_accesos") == [(2,)]
    assert en_app_db(m, "PRAGMA foreign_key_check") == []
    for persona in ("ana", "eva", "ignacio"):  # dueña, con acceso y principal
        with m.cuentas.base.leer() as con, pytest.raises(sqlite3.IntegrityError):
            con.execute("DELETE FROM cuentas WHERE id = ?", (m.id[persona],))
