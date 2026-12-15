"""POST /importar (Sesión 13a): 200 con informe, 422 si la carga se detiene y 413 si es muy grande."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from apoyo_importacion import PLANILLA_A, grilla_minima, planilla_minima
from app import main
from app.main import app

cliente = TestClient(app)
TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _subir(contenido: bytes, **form: str):
    return cliente.post("/importar", files={"archivo": ("planilla.xlsx", contenido, TIPO_XLSX)}, data=form)


def test_importar_fixture_a() -> None:
    r = _subir(PLANILLA_A.read_bytes())
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["cargada"] is True and cuerpo["informe"]["cargada"] is True
    assert cuerpo["resumen"]["clases"] == 18
    assert {"nivel", "codigo", "hoja", "celda", "mensaje", "texto"} == set(cuerpo["informe"]["avisos"][0])
    assert "datos" not in cuerpo  # los datos limpios los guarda el escenario (13b)


def test_falta_hoja_da_422() -> None:
    r = _subir(planilla_minima(MALLAS=None))
    assert r.status_code == 422
    assert r.json()["informe"]["errores"][0]["codigo"] == "hoja_faltante"


def test_archivo_ilegible_da_422() -> None:
    r = _subir(b"no es un xlsx")
    assert r.status_code == 422
    assert r.json()["informe"]["errores"][0]["codigo"] == "archivo_ilegible"


def test_archivo_grande_da_413(monkeypatch) -> None:
    monkeypatch.setattr(main, "LIMITE_BYTES", 100)
    r = _subir(planilla_minima())
    assert r.status_code == 413
    assert r.json()["informe"]["errores"][0]["codigo"] == "archivo_demasiado_grande"


def test_siglas_con_guion_por_formulario() -> None:
    grilla = grilla_minima({(3, 0): ["ABC10-2-01", "CATEDRA", ""]})
    r = _subir(planilla_minima(HorariosYSalas=grilla), siglas_con_guion=" ABC10-2 , FIN100-14")
    assert r.status_code == 200 and r.json()["resumen"]["asignaturas"] == 1
    r = _subir(planilla_minima(), siglas_con_guion="FIN100")
    assert r.status_code == 422
    assert r.json()["informe"]["errores"][0]["codigo"] == "siglas_con_guion_invalida"


@pytest.mark.parametrize("vacio", ["", "  ", " , "])
def test_siglas_con_guion_vacias_usan_el_valor_por_defecto(vacio: str) -> None:
    """R5 (equipo, 2026-12-15): ``FIN100-1401`` sigue avisándose; con la lista vacía se leería como FIN100."""
    contenido = planilla_minima(HorariosYSalas=grilla_minima({(3, 0): ["FIN100-1401", "CATEDRA", ""]}))
    r = _subir(contenido, siglas_con_guion=vacio)
    assert r.status_code == 200 and r.json() == _subir(contenido).json()
    assert "paralelo_invalido" in [a["codigo"] for a in r.json()["informe"]["avisos"]]


def test_sin_archivo_da_422_de_fastapi() -> None:
    assert cliente.post("/importar").status_code == 422


def test_salud_sigue() -> None:
    assert cliente.get("/salud").json() == {"estado": "ok"}
