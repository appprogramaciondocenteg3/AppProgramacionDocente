"""Ayudantes de las pruebas del escenario (Sesión 13b): el escenario B como XLSX y un cliente HTTP.

Las carpetas son siempre temporales (``tmp_path``): nunca se usa ``ESCENARIOS_DIR``.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from apoyo import FIXTURES
from apoyo_importacion import ALUMNOS_MINIMA, MALLAS_MINIMA, xlsx
from app.main import crear_app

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


def cliente(carpeta: Path) -> TestClient:
    """Una aplicación recién arrancada sobre ``carpeta``."""
    return TestClient(crear_app(carpeta), raise_server_exceptions=False)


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
