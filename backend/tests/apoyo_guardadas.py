"""Ayudantes de las pruebas de las consultas guardadas (Sesión BD4). Todas las cuentas son inventadas."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest

from apoyo_escenario import carpeta_bd, ingresar
from app.main import crear_app

BASE = "/historico/guardadas"
SQL = "SELECT periodo, count(*) AS n FROM alumnos GROUP BY periodo ORDER BY periodo;  -- cuántos, así"
IGNACIO = "ignacio@ejemplo.invalid"


@pytest.fixture
def m(tmp_path) -> SimpleNamespace:
    """Un cliente por persona. Ignacio es el principal; Ana guarda; Eva y Otro son administradores."""
    app = crear_app(tmp_path, carpeta_bd(tmp_path))
    gente = {n: ingresar(app, "administrador", f"{n}@ejemplo.invalid") for n in ("ignacio", "ana", "eva", "otro")}
    cuentas = app.state.cuentas
    cuentas.designar_principal(IGNACIO)
    lector = ingresar(app, "lector")
    ids = {c.correo.split("@")[0]: c.id for c in cuentas.listar()}
    return SimpleNamespace(app=app, cuentas=cuentas, carpeta=tmp_path, id=ids, lector=lector, **gente)


def guardar(c, nombre="Por periodo", sql=SQL) -> dict:
    r = c.post(BASE, json={"nombre": nombre, "sql": sql})
    assert r.status_code == 201, r.text
    return r.json()


def dar(m, g: dict, a: str, permiso: str = "ejecutar", quien=None):
    return (quien or m.ignacio).put(f"{BASE}/{g['id']}/accesos/{m.id[a]}", json={"permiso": permiso})


def borrar(c, g: dict, version: int = 1, confirmar: str = "true"):
    return c.delete(f"{BASE}/{g['id']}", params={"version": version, "confirmar": confirmar})


def cambiar(c, g: dict, version: int = 1, **que):
    return c.patch(f"{BASE}/{g['id']}", json={"version": version, **que})


def correr(c, g: dict):
    return c.post(f"{BASE}/{g['id']}/correr")


def error(r, estado: int, codigo: str) -> None:
    assert (r.status_code, r.json()["codigo"]) == (estado, codigo), r.text
    assert r.json()["mensaje"]


def nombres(c) -> list[str]:
    r = c.get(BASE)
    assert r.status_code == 200, r.text
    return [g["nombre"] for g in r.json()["guardadas"]]


def acciones(m) -> list[tuple]:
    return [(a["persona"].split("@")[0], a["accion"], a["guardadaId"], a["paraPersona"])
            for a in m.ana.get("/acciones").json()["acciones"]]


def en_app_db(m, orden: str) -> list[tuple]:
    with closing(sqlite3.connect(carpeta_bd(m.carpeta) / "app.db")) as con:
        return con.execute(orden).fetchall()
