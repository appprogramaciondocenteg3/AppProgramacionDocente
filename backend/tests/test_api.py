"""API REST de punta a punta sobre el escenario demo, con TestClient."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.http import escenarios as http_escenarios
from app.main import crear_app
from tests.paridad import esperados

DEMO = Path(__file__).resolve().parents[2] / "fixtures" / "escenario-demo"
ESPERADO = esperados("escenario-demo")


def _archivos() -> list[tuple[str, tuple[str, bytes, str]]]:
    return [("archivos", (p.name, p.read_bytes(), "text/csv")) for p in sorted(DEMO.glob("*.csv"))]


def _importar(cliente: TestClient) -> dict[str, Any]:
    r = cliente.post("/escenarios/importar", files=_archivos(), data={"replicas": "20"})
    assert r.status_code == 201, r.text
    cuerpo: dict[str, Any] = r.json()
    return cuerpo


@pytest.fixture
def cliente() -> TestClient:
    return TestClient(crear_app())


def test_importar_y_ver_el_escenario(cliente: TestClient) -> None:
    imp = _importar(cliente)
    assert imp["version"] == 1
    assert [p["columna"] for p in imp["informe"]] == ["capacidad"]
    v = cliente.get(f"/escenarios/{imp['escenarioId']}").json()
    assert v["replicas"] == 20 and len(v["bloques"]) == 35
    assert [b["etiqueta"] for b in v["bloques"] if b["protegido"]] == ["Ju 7 - 8"]
    assert [s["nombre"] for s in v["salas"]][:2] == ["D-101", "D-102"]
    assert v["resumen"] == ESPERADO["conMejoraLocal"]["resumen"]
    assert v["asignaturas"][0] == {"clave": "DMO1101", "nombre": "Demo 1.1", "semestre": 1}
    assert {c["paralelo"] for c in v["clases"] if c["replica"]} and not any(c["excluida"] for c in v["clases"])
    assert sum(p["inscritos"] for p in v["paralelos"]) == sum(ESPERADO["conMejoraLocal"]["ocupacion"].values())


def test_importar_con_un_problema_que_bloquea(cliente: TestClient) -> None:
    archivos = [a for a in _archivos() if a[1][0] != "clases.csv"]
    r = cliente.post("/escenarios/importar", files=archivos)
    assert r.status_code == 422
    assert r.json()["escenarioId"] is None
    assert {"archivo": "clases", "fila": None, "columna": None, "motivo": "Falta la tabla clases",
            "gravedad": "bloquea"} in r.json()["informe"]


def test_importar_mas_de_lo_permitido(cliente: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(http_escenarios, "MAX_SUBIDA", 1000)
    assert cliente.post("/escenarios/importar", files=_archivos()).status_code == 413


def test_evaluar_y_sugerir_dan_lo_mismo_que_el_codigo_antiguo(cliente: TestClient) -> None:
    id_ = _importar(cliente)["escenarioId"]
    m = ESPERADO["movimientos"][0]
    r = cliente.post(f"/escenarios/{id_}/evaluar", json={"paralelo": m["paralelo"], "bloqueDesde": m["desde"],
                                                         "bloqueHasta": m["hasta"]}).json()
    assert {k: v for k, v in r["resumen"].items() if k != "conflictos"} == m["resumen"]
    assert isinstance(r["salas"], list) and "estudiantes" in r
    s = ESPERADO["sugerencias"][0]
    r = cliente.post(f"/escenarios/{id_}/sugerencias", json={"paralelo": s["paralelo"], "bloqueDesde": s["desde"]})
    assert r.json()["sugerencias"] == s["lista"]


def test_aplicar_sube_la_version_y_una_version_vieja_da_409(cliente: TestClient) -> None:
    id_ = _importar(cliente)["escenarioId"]
    v = cliente.get(f"/escenarios/{id_}").json()
    clase = next(c for c in v["clases"] if c["sala"] == "D-101" and not c["replica"])
    ocupados = {c["bloque"] for c in v["clases"] if c["sala"] == "D-101"}
    propios = next(p["bloques"] for p in v["paralelos"] if p["paralelo"] == clase["paralelo"])
    hasta = next(b for b in range(35) if b not in ocupados and b not in propios and b != 24)
    pedido = {"paralelo": clase["paralelo"], "bloqueDesde": clase["bloque"], "bloqueHasta": hasta, "sala": "D-101",
              "version": 1}
    r = cliente.post(f"/escenarios/{id_}/movimientos", json=pedido)
    assert r.status_code == 200, r.text
    assert r.json()["escenario"]["version"] == 2 and isinstance(r.json()["alumnosQueCambian"], int)
    r = cliente.post(f"/escenarios/{id_}/movimientos", json=pedido)
    assert r.status_code == 409 and "cambió" in r.json()["detalle"]


def test_movimiento_del_spec_prototipo_v1(cliente: TestClient) -> None:
    """El movimiento de specs/prototipo-v1/SPEC.md, «Verificación de punta a punta», de punta a punta."""
    id_ = _importar(cliente)["escenarioId"]
    antiguo = next(m for s in ESPERADO["sugerencias"] if s["paralelo"] == "DMO1101-01"
                   for m in s["lista"] if m["idHasta"] == 32)
    pedido = {"paralelo": "DMO1101-01", "bloqueDesde": 8, "bloqueHasta": 32}
    ev = cliente.post(f"/escenarios/{id_}/evaluar", json=pedido).json()
    assert ev["resumen"]["deltaAlumnosConChoque"] == antiguo["deltaAlumnosConChoque"] == -22  # -1,1 por semestre
    assert ev["resumen"]["conflictos"] == [] and next(s for s in ev["salas"] if s["misma"])["nombre"] == "D-202"
    r = cliente.post(f"/escenarios/{id_}/movimientos", json={**pedido, "sala": "D-202", "version": 1}).json()
    assert r["escenario"]["resumen"]["alumnosConChoque"] == 22.7  # antes 24,3: reparto completo (V-08)
    assert r["deltaAlumnosConChoque"] == pytest.approx(-1.6) and r["alumnosQueCambian"] == 107


def test_errores_con_mensaje(cliente: TestClient) -> None:
    assert cliente.get("/escenarios/no-existe").status_code == 404
    id_ = _importar(cliente)["escenarioId"]
    v = cliente.get(f"/escenarios/{id_}").json()
    clase = next(c for c in v["clases"] if not c["replica"])
    pedido = {"paralelo": clase["paralelo"], "bloqueDesde": clase["bloque"], "bloqueHasta": 3, "sala": "D-202 B",
              "version": 1}
    r = cliente.post(f"/escenarios/{id_}/movimientos", json=pedido)
    assert (r.status_code, r.json()["detalle"]) == (422, "Esa sala es una réplica de otra: elige una sala de verdad.")
    r = cliente.post(f"/escenarios/{id_}/evaluar", json={"paralelo": clase["paralelo"], "bloqueDesde": 40,
                                                         "bloqueHasta": 1})
    assert r.status_code == 422


@pytest.mark.parametrize("formato", ["csv", "xlsx"])
def test_exportar_y_volver_a_importar(cliente: TestClient, formato: str) -> None:
    id_ = _importar(cliente)["escenarioId"]
    r = cliente.get(f"/escenarios/{id_}/exportar", params={"formato": formato})
    assert r.status_code == 200
    nombre = {"csv": "horario-v1.zip", "xlsx": "horario-v1.xlsx"}[formato]
    assert r.headers["content-disposition"] == f'attachment; filename="{nombre}"'
    otra = cliente.post("/escenarios/importar", files=[("archivos", (nombre, r.content, "application/octet-stream"))])
    assert otra.status_code == 201
    assert cliente.get(f"/escenarios/{otra.json()['escenarioId']}").json()["resumen"] == \
        ESPERADO["conMejoraLocal"]["resumen"]
    assert cliente.get(f"/escenarios/{id_}/exportar", params={"formato": "pdf"}).status_code == 422
