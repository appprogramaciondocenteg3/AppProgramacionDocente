"""El motor es lógica pura: sin E/S ni FastAPI (CLAUDE.md, Arquitectura)."""

import ast
from pathlib import Path

import pytest

MOTOR = Path(__file__).resolve().parents[1] / "motor"
PROHIBIDOS = {"fastapi", "starlette", "json", "pathlib", "os", "io", "shutil", "subprocess", "random"}


@pytest.mark.parametrize("archivo", sorted(MOTOR.rglob("*.py")), ids=lambda p: p.relative_to(MOTOR).as_posix())
def test_sin_imports_de_e_s(archivo):
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    importados = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            importados |= {a.name.split(".")[0] for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.level == 0:
            importados.add(nodo.module.split(".")[0])
    assert not importados & PROHIBIDOS
    assert "open(" not in archivo.read_text(encoding="utf-8")


@pytest.mark.parametrize("archivo", sorted(MOTOR.rglob("*.py")), ids=lambda p: p.relative_to(MOTOR).as_posix())
def test_modulos_de_menos_de_400_lineas(archivo):
    assert len(archivo.read_text(encoding="utf-8").splitlines()) < 400
