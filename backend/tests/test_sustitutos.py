"""Textos con un sustituto UTF-16 suelto en los pedidos (revisión de la Sesión 13c2, H4), con datos inventados.

JSON admite ``"\\ud800"``, pero un texto con un sustituto suelto no se puede escribir en UTF-8: antes, un cambio
así respondía 500 y quedaba guardado, y desde entonces ``GET /escenarios/{id}`` daba 500, también tras
reiniciar. Ahora todo cuerpo JSON de ``/escenarios`` con uno, en un valor o en una clave, es un 422
``pedido_mal_formado`` y no se guarda nada. La excepción es ``POST …/prediccion``: un sustituto en
``parametros`` ya era ``parametros_invalidos`` (``test_escenario.py › test_parametro_desconocido``).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from apoyo_escenario import cliente, crear_b, predecir
from app.validacion import ruta_con_sustituto


def _enviar(c: TestClient, metodo: str, ruta: str, cuerpo: Any) -> Any:
    """El cuerpo escrito con ``json.dumps``: así el sustituto viaja escapado (``\\ud800``), como lo
    mandaría un navegador; ``json=`` de httpx no lo puede codificar."""
    return c.request(metodo, ruta, content=json.dumps(cuerpo), headers={"content-type": "application/json"})


def _profesor(version: int, nombre: str) -> dict[str, Any]:
    return {"version": version, "cambio": {"tipo": "profesor", "paralelo": "AAA1001-01", "actividad": "CATEDRA",
                                           "profesores": [nombre]}}


@pytest.fixture
def b(tmp_path: Path) -> tuple[TestClient, str]:
    """El escenario B con su predicción (versión 2)."""
    c = cliente(tmp_path)
    url = crear_b(c)
    assert predecir(c, url, 1).status_code == 200
    return c, url


def _sin_cambios(carpeta: Path, url: str, version: int) -> None:
    """Otra aplicación sobre la misma carpeta (como tras reiniciar) lee el escenario, sin versión nueva."""
    r = cliente(carpeta).get(url)
    assert r.status_code == 200, r.text
    assert r.json()["version"] == version


def test_corregir_profesor_con_sustituto_es_422_y_no_se_guarda(b, tmp_path) -> None:
    c, url = b
    r = _enviar(c, "POST", f"{url}/cambios", _profesor(2, "\ud800EVA"))
    assert r.status_code == 422, r.text
    d = r.json()
    assert d["codigo"] == "pedido_mal_formado"
    assert d["mensaje"] == ("Pedido mal formado: cambio.profesores[0] trae un carácter que no es válido "
                            "(un sustituto UTF-16 suelto).")
    assert c.get(url).status_code == 200
    _sin_cambios(tmp_path, url, 2)
    # El mismo cambio con un nombre válido se aplica con la misma versión: la anterior no la gastó.
    assert _enviar(c, "POST", f"{url}/cambios", _profesor(2, "EVA")).status_code == 200


def test_un_par_de_sustitutos_es_un_caracter_valido(b, tmp_path) -> None:
    """``\\ud83d\\ude00`` es un par (😀): JSON lo lee como un solo carácter, que sí se acepta."""
    c, url = b
    r = _enviar(c, "POST", f"{url}/cambios", _profesor(2, "EVA \ud83d\ude00"))
    assert r.status_code == 200, r.text
    _sin_cambios(tmp_path, url, 3)


@pytest.mark.parametrize(("metodo", "ruta", "cuerpo"), [
    ("POST", "cambios", {"version": 2, "cambio": {"tipo": "profesores", "paralelo": "\udfffAAA1001-01"}}),
    ("POST", "cambios", {"version": 2, "cambio": {"tipo": "eliminarVarios", "fuera": ["AAA1001-01", "\ud800"]}}),
    ("POST", "cambios", {"version": 2, "cambio": {"tipo": "disponibilidad", "sigla": "\ud800", "bloque": 0}}),
    ("POST", "cambios", {"version": 2, "cambio": {"tipo": "mover", "\ud800": 1}}),
    ("POST", "cambios", {"version": 2, "\ud800cambio": {}}),
    ("PATCH", "configuracion", {"version": 2, "usarBusquedaLocal": True, "\ud800": 1}),
    ("POST", "deshacer", {"version": 2, "nota": "\ud800"}),
    ("POST", "fotografia", {"version": 2, "usarBusquedaLocal": "\ud800"}),
    ("POST", "sugerencias", {"paralelo": "AAA1001-01", "bloqueDesde": 0, "profesorSupuesto": "\ud800"}),
    ("POST", "analisis", {"paralelo": "\ud800"}),
    ("POST", "simular", {"paralelo": "AAA1001-01", "bloqueDesde": 0, "destino": 1, "profesorSupuesto": "\ud800"}),
])
def test_todo_pedido_con_sustituto_es_422(b, tmp_path, metodo, ruta, cuerpo) -> None:
    c, url = b
    r = _enviar(c, metodo, f"{url}/{ruta}", cuerpo)
    assert r.status_code == 422, r.text
    d = r.json()
    assert d["codigo"] == "pedido_mal_formado"
    assert "sustituto UTF-16 suelto" in d["mensaje"]
    _sin_cambios(tmp_path, url, 2)


@pytest.mark.parametrize(("valor", "ruta"), [
    ("EVA", None),
    ("EVA \U0001F600", None),
    ("\ud800", "el pedido"),
    ({"a": ["x", "y\udc00"]}, "a[1]"),
    ({"a": {"b": "\ud800"}}, "a.b"),
    ({"a": {"\ud800": 1}}, "una clave de a"),
    ({"\ud800": 1}, "una clave del pedido"),
    ({"una clave": {"b": "\ud800"}}, "un campo.b"),
    ([1, "\ud800"], "el pedido[1]"),
    ({"a": 1, "b": None, "c": True, "d": 1.5}, None),
])
def test_ruta_con_sustituto(valor, ruta) -> None:
    assert ruta_con_sustituto(valor) == ruta
