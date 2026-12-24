"""Ayudantes de las pruebas del histórico (Sesión BD1): archivar por HTTP y leer ``datos.db`` por fuera."""

from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from apoyo_escenario import carpeta_bd, importar
from apoyo_importacion import PLANILLA_A, RAIZ, grilla_minima, planilla_minima

SPEC = RAIZ / "specs" / "historico-base" / "SPEC.md"


def crear(c: TestClient, contenido: bytes | None = None) -> str:
    r = importar(c, PLANILLA_A.read_bytes() if contenido is None else contenido)
    assert r.status_code == 201, r.text
    return f"/escenarios/{r.json()['escenarioId']}"


def con_clases(clases: dict[tuple[int, int], list[Any]], salas: int = 2, **hojas: Any) -> bytes:
    return planilla_minima(HorariosYSalas=grilla_minima(clases, salas), **hojas)


def archivar(c: TestClient, url: str, version: int = 1, periodo: str = "2027-1") -> Any:
    return c.post("/historico/cargas", json={"escenarioId": url.rsplit("/", 1)[1], "version": version, "periodo": periodo})


def archivado(c: TestClient, url: str, version: int = 1, periodo: str = "2027-1") -> dict[str, Any]:
    r = archivar(c, url, version, periodo)
    assert r.status_code == 201, r.text
    cuerpo: dict[str, Any] = r.json()
    return cuerpo


def cambiar(c: TestClient, url: str, version: int, **cambio: Any) -> int:
    r = c.post(f"{url}/cambios", json={"version": version, "cambio": cambio})
    assert r.status_code == 200, r.text
    return version + 1


def ruta_base(carpeta: Path) -> Path:
    return carpeta_bd(carpeta) / "datos.db"


def sql(carpeta: Path, consulta: str, *valores: Any) -> list[tuple[Any, ...]]:
    with closing(sqlite3.connect(f"{ruta_base(carpeta).as_uri()}?mode=ro", uri=True)) as con:
        return con.execute(consulta, valores).fetchall()


def objetos(carpeta: Path, tipo: str) -> list[str]:
    return [n for (n,) in sql(carpeta, "SELECT name FROM sqlite_schema WHERE type = ? AND name NOT LIKE 'sqlite_%'", tipo)]


def tablas_de_la_carga(carpeta: Path) -> list[str]:
    """Las que cuelgan de una carga del horario. Las de los alumnos no (Sesión BD2)."""
    return [t for t in objetos(carpeta, "table") if not t.startswith("t_alumno")]


def todas_las_celdas(carpeta: Path) -> set[str]:
    """Cada valor de cada tabla, como texto."""
    return {str(v) for t in objetos(carpeta, "table") for f in sql(carpeta, f"SELECT * FROM {t}") for v in f}


def consulta(numero: str, spec: Path = SPEC) -> str:
    """La consulta ``numero`` («3a», «4»…), tal como está escrita en el SPEC: la sección 2 del de la BD1, por defecto."""
    m = re.search(rf"^\*\*{numero}\. .*?```sql\n(.*?)```", spec.read_text(encoding="utf-8"), re.S | re.M)
    assert m, numero
    return m[1]
