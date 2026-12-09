"""Regla de dependencias de la arquitectura hexagonal (docs/ARQUITECTURA.md).

- import-linter: ``app → motor.aplicacion → motor.dominio``, nunca al revés, y ``motor`` no importa
  app/, frameworks web ni bibliotecas de archivos (contratos en pyproject.toml).
- Revisión del código fuente: ``motor/dominio`` solo usa la biblioteca estándar (para poder correr en
  Pyodide, V-15); ``motor/`` no hace E/S ni guarda estado global; módulos de menos de 400 líneas.
"""

import ast
import sys
from pathlib import Path

import pytest
from importlinter.cli import lint_imports

BACKEND = Path(__file__).resolve().parents[1]
MOTOR = BACKEND / "motor"
DOMINIO = MOTOR / "dominio"

# Módulos de la biblioteca estándar que hacen E/S, dependen del entorno o no son deterministas.
PROHIBIDOS_EN_MOTOR = {
    "os", "io", "sys", "pathlib", "glob", "shutil", "tempfile", "subprocess", "socket", "urllib", "http",
    "sqlite3", "csv", "pickle", "shelve", "logging", "random", "time", "datetime", "threading", "asyncio",
}
FUNCIONES_PROHIBIDAS = {"open", "input", "print", "exec", "eval", "__import__"}
MAX_LINEAS = 400


def _modulos(carpeta: Path) -> list[Path]:
    return sorted(carpeta.rglob("*.py"))


def _importados(arbol: ast.AST) -> list[str]:
    nombres: list[str] = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres += [alias.name for alias in nodo.names]
        elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0 and nodo.module:
            nombres.append(nodo.module)
    return nombres


def test_contratos_de_import_linter() -> None:
    assert lint_imports(config_filename=str(BACKEND / "pyproject.toml"), no_cache=True) == 0


@pytest.mark.parametrize("ruta", _modulos(DOMINIO), ids=lambda p: p.name)
def test_dominio_solo_usa_la_biblioteca_estandar(ruta: Path) -> None:
    for nombre in _importados(ast.parse(ruta.read_text(encoding="utf-8"))):
        raiz = nombre.split(".")[0]
        if raiz == "motor":
            assert nombre.startswith("motor.dominio"), f"{ruta.name} importa {nombre}"
        else:
            assert raiz in sys.stdlib_module_names, f"{ruta.name} importa {nombre}, que no es de la biblioteca estándar"


@pytest.mark.parametrize("ruta", _modulos(MOTOR), ids=lambda p: str(p.relative_to(MOTOR)))
def test_motor_sin_entrada_salida_ni_estado_global(ruta: Path) -> None:
    texto = ruta.read_text(encoding="utf-8")
    arbol = ast.parse(texto)
    for nombre in _importados(arbol):
        assert nombre.split(".")[0] not in PROHIBIDOS_EN_MOTOR, f"{ruta.name} importa {nombre}"
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name):
            assert nodo.func.id not in FUNCIONES_PROHIBIDAS, f"{ruta.name}:{nodo.lineno} llama a {nodo.func.id}()"
        assert not isinstance(nodo, ast.Global), f"{ruta.name}:{nodo.lineno} usa global"
    # Estado global mutable: listas, diccionarios o conjuntos a nivel de módulo (las constantes van en tuplas).
    for nodo in arbol.body:
        valor = nodo.value if isinstance(nodo, ast.Assign | ast.AnnAssign) else None
        mutable = (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)
        assert not isinstance(valor, mutable), f"{ruta.name}:{nodo.lineno} define estado global mutable"
    assert len(texto.splitlines()) < MAX_LINEAS, f"{ruta.name} tiene {MAX_LINEAS} líneas o más"
