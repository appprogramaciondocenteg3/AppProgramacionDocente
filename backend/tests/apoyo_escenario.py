"""Ayudantes de las pruebas del escenario (Sesión 13b): el escenario B como XLSX y un cliente HTTP.

Las carpetas son siempre temporales (``tmp_path``): nunca se usa ``ESCENARIOS_DIR``.
"""

from __future__ import annotations

import json
import tempfile
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from apoyo import FIXTURES
from apoyo_importacion import ALUMNOS_MINIMA, MALLAS_MINIMA, xlsx
from app.cuentas.modelo import ErrorCuenta, Tipo
from app.main import crear_app

CLAVE = "clave-inventada-1"  # la contraseña de las cuentas de prueba

# 1 réplica (R del escenario B) y sin ruido: cada alumno toma justo lo que tiene pendiente.
PARAMETROS_B = {"N_SIMULACIONES": 1, "SEMILLA": 12345, "MAX_CREDITOS": 23, "RUIDO_PROB": 0, "RUIDO_PRIORIDAD": 0,
                "PESO_PRERREQ": 0, "PROB_DEL_CURSO_REAL": True, "PERIODO_IMPAR": True,
                "RESTRINGIR_HOM_ADELANTO": True, "N_OPTATIVOS": 4, "INGRESOS": {"ICI": 0, "ICD": 0, "INF": 0}}


def leer_b(nombre: str) -> Any:
    return json.loads((FIXTURES / "escenario-b" / nombre).read_text(encoding="utf-8"))


def planilla_b(**cambios: list[list[Any]]) -> bytes:
    """El escenario B como XLSX: su grilla, una MALLAS con sus 5 asignaturas (una por semestre)
    y una ALUMNOS con los 9 alumnos, cuyas pendientes son lo que piden en ``prediccion.json``."""
    claves = ["AAA1001", "BBB2002", "CCC3003", "DDD4004", "MAT1000"]
    mallas = [MALLAS_MINIMA[0]] + [[c, 4, "", s, "", "SI", "", "ICI", 1] for s, c in enumerate(claves, 1)]
    alumnos = [ALUMNOS_MINIMA[0]] + [["INGENIERÍA CIVIL INFORMÁTICA", "101-2", "", pide, 0]
                                     for _, pide in leer_b("prediccion.json")[1:]]
    return xlsx({"HorariosYSalas": leer_b("horario.json"), "MALLAS": mallas, "ALUMNOS": alumnos, **cambios})


def carpeta_bd(carpeta: Path) -> Path:
    """Al lado de ``carpeta`` y no dentro: hay pruebas que miran qué quedó en la de los escenarios."""
    return carpeta.parent / f"{carpeta.name}-bd"


def ingresar(app: Any, tipo: Tipo = "administrador", correo: str = "") -> TestClient:
    """Un cliente que ya entró a ``app`` (Sesión 13d) con una cuenta inventada, que se crea si falta. Va por
    ``https``: la cookie es ``Secure``."""
    correo = correo or f"{tipo}@ejemplo.invalid"
    with suppress(ErrorCuenta):  # ya existe: otra aplicación sobre la misma carpeta
        app.state.cuentas.crear(correo, tipo, CLAVE, debe_cambiar=False)
    c = TestClient(app, base_url="https://testserver", raise_server_exceptions=False)
    r = c.post("/sesion", json={"correo": correo, "contrasena": CLAVE})
    assert r.status_code == 200, r.text
    return c


def cliente(carpeta: Path | None) -> TestClient:
    """Una aplicación recién arrancada sobre ``carpeta``, con un administrador ya dentro."""
    bd = carpeta_bd(carpeta) if carpeta else Path(tempfile.mkdtemp(prefix="pd-bd-"))
    return ingresar(crear_app(carpeta, bd))


def importar(c: TestClient, contenido: bytes, **form: str) -> Any:
    return c.post("/escenarios/importar", files={"archivo": ("planilla.xlsx", contenido)}, data=form)


def crear_b(c: TestClient) -> str:
    r = importar(c, planilla_b())
    assert r.status_code == 201, r.text
    return f"/escenarios/{r.json()['escenarioId']}"


def predecir(c: TestClient, url: str, version: int, **cambios: Any) -> Any:
    return c.post(f"{url}/prediccion", json={"version": version, "parametros": {**PARAMETROS_B, **cambios}})


def alterar(carpeta: Path, url: str, cambio: Callable[[dict[str, Any]], None]) -> TestClient:
    """Cambia el archivo guardado del escenario y arranca otra aplicación sobre la carpeta."""
    archivo = carpeta / (url.rsplit("/", 1)[1] + ".json")
    d = json.loads(archivo.read_text(encoding="utf-8"))
    cambio(d)
    archivo.write_text(json.dumps(d), encoding="utf-8")
    return cliente(carpeta)


def sin_modo_ventanas(d: dict[str, Any]) -> None:
    """Para ``alterar``: el escenario como se guardaba antes de la Sesión 13g, sin ``modoVentanas``
    (las ventanas en el modo antiguo, el de los esperados G-xx)."""
    del d["configuracion"]["modoVentanas"]


def b_antiguo(carpeta: Path) -> tuple[TestClient, str]:
    """El escenario B con su predicción, guardado antes de la Sesión 13g: sus cifras son las de G-06,
    G-09 a G-12. Devuelve el cliente (otra aplicación sobre ``carpeta``) y la url."""
    url = crear_b(cliente(carpeta))
    c = alterar(carpeta, url, sin_modo_ventanas)
    assert predecir(c, url, 1).status_code == 200
    return c, url
