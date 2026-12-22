"""Configuración común de las pruebas.

Las pruebas de paridad comparan el motor Python con el código antiguo de dos formas:

- ``esperado("G-01")`` lee ``tools/paridad/esperados/G-01.json`` (generado con
  ``node tools/paridad/generar-esperados.js``). Igualdad exacta, no aproximada.
- ``legacy_cliente(codigo, **globales)`` ejecuta ``codigo`` con funciones del navegador
  (``PF_App.html``, extraídas por ``tools/paridad/cargar-cliente.js``) y el motor antiguo,
  con ``globales`` (datos JSON) puestas como variables globales; devuelve el valor de la
  última expresión. Sesión 11. ``legacy_diagnosticos`` es lo mismo con los diagnósticos y
  las exportaciones del navegador (Sesión 12), y ``legacy_ediciones``, con además las otras
  ediciones (Sesión 11b).
- ``legacy_js(expresion)`` evalúa una expresión en ``PF_Todo.gs`` cargado con
  ``tools/paridad/cargar-legacy.js`` y devuelve su resultado en JSON. Si no hay
  ``node``, **falla**: los criterios del SPEC dependen de estas comparaciones.
  Para omitirlas a propósito (p. ej. una máquina sin Node), define
  ``PARIDAD_SIN_NODE=1``. Sirve para casos que no están en ``esperados/``.

El motor nunca lee estos archivos: solo las pruebas.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

import pytest

from app.cuentas import contrasenas

contrasenas.COSTO = (2**4, 8, 1)  # las pruebas entran cientos de veces; el costo real, en test_ingreso.py

RAIZ = Path(__file__).resolve().parents[2]
ESPERADOS = RAIZ / "tools" / "paridad" / "esperados"
CARGAR_LEGACY = RAIZ / "tools" / "paridad" / "cargar-legacy.js"
CARGAR_CLIENTE = RAIZ / "tools" / "paridad" / "cargar-cliente.js"


@pytest.fixture(scope="session")
def esperado() -> Callable[[str], dict[str, Any]]:
    """Devuelve una función que carga ``esperados/<id>.json``."""

    def cargar(id_caso: str) -> dict[str, Any]:
        ruta = ESPERADOS / f"{id_caso}.json"
        with ruta.open(encoding="utf-8") as f:
            datos = json.load(f)
        assert datos["id"] == id_caso
        return datos

    return cargar


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        if os.environ.get("PARIDAD_SIN_NODE") == "1":
            pytest.skip("PARIDAD_SIN_NODE=1: se omite la comparación en vivo con el código antiguo")
        pytest.fail(
            "node no está instalado: las comparaciones en vivo con PF_Todo.gs no pueden correr. "
            "Instala Node 18+ o define PARIDAD_SIN_NODE=1 para omitirlas a propósito."
        )
    return node


def _ejecutor_cliente(opciones: dict[str, Any]) -> Callable[..., Any]:
    node = _node()

    def ejecutar(codigo: str, **globales: Any) -> Any:
        programa = (
            f"const cl = require({json.dumps(str(CARGAR_CLIENTE))});"
            f"const c = cl.cargarCliente({json.dumps(opciones)});"
            f"Object.assign(c, JSON.parse({json.dumps(json.dumps(globales, ensure_ascii=False))}));"
            f"const r = cl.evaluar(c, {json.dumps(codigo)});"
            "process.stdout.write(JSON.stringify(r === undefined ? null : r));"
        )
        salida = subprocess.run([node, "-"], input=programa, capture_output=True, cwd=RAIZ, encoding="utf-8")
        if salida.returncode != 0:
            raise RuntimeError("Node falló:\n" + salida.stderr[-3000:])
        return json.loads(salida.stdout)

    return ejecutar


@pytest.fixture(scope="session")
def legacy_cliente() -> Callable[..., Any]:
    """Ejecuta código con las funciones del navegador de ``PF_App.html`` (Sesión 11)."""
    return _ejecutor_cliente({})


@pytest.fixture(scope="session")
def legacy_diagnosticos() -> Callable[..., Any]:
    """Como ``legacy_cliente``, con además los diagnósticos y las exportaciones del navegador (Sesión 12)."""
    return _ejecutor_cliente({"diagnosticos": True})


@pytest.fixture(scope="session")
def legacy_ediciones() -> Callable[..., Any]:
    """Como ``legacy_diagnosticos``, con además las otras ediciones del navegador (Sesión 11b)."""
    return _ejecutor_cliente({"ediciones": True})


@pytest.fixture(scope="session")
def legacy_consultas() -> Callable[..., Any]:
    """Como ``legacy_diagnosticos``, con además ``siglasPorTipo``, ``tipoProfesor`` y ``alumnosConClase`` (Sesión 13e)."""
    return _ejecutor_cliente({"consultas": True})


@pytest.fixture(scope="session")
def legacy_js() -> Callable[[str], Any]:
    """Evalúa ``expresion`` con el motor antiguo (``m`` = contexto de PF_Todo.gs)."""
    node = shutil.which("node")
    if node is None:
        if os.environ.get("PARIDAD_SIN_NODE") == "1":
            pytest.skip("PARIDAD_SIN_NODE=1: se omite la comparación en vivo con el código antiguo")
        pytest.fail(
            "node no está instalado: las comparaciones en vivo con PF_Todo.gs no pueden correr. "
            "Instala Node 18+ o define PARIDAD_SIN_NODE=1 para omitirlas a propósito."
        )

    def evaluar(expresion: str) -> Any:
        programa = (
            f"const m = require({json.dumps(str(CARGAR_LEGACY))}).cargarMotor();"
            f"const r = (function () {{ return {expresion}; }})();"
            "process.stdout.write(JSON.stringify(r));"
        )
        # El programa va por la entrada estándar: con ``-e``, una grilla grande pasa
        # el límite de largo de la línea de comandos de Windows (32 767 caracteres).
        salida = subprocess.run(
            [node, "-"],
            input=programa,
            capture_output=True,
            check=True,
            cwd=RAIZ,
            encoding="utf-8",
        )
        return json.loads(salida.stdout)

    return evaluar


CARGAR_TEST_GS = RAIZ / "tools" / "paridad" / "cargar-test-gs.js"


@pytest.fixture(scope="session")
def legacy_test_gs() -> Callable[..., Any]:
    """``legacy_test_gs("calcularProbAprobacion_", datos, aprob)``: corre una función pura de
    ``test.gs`` (componente G) en Node con esos argumentos (JSON) y devuelve su resultado.
    Sesión 13a; solo con datos inventados."""
    node = _node()

    def correr(funcion: str, *args: Any) -> Any:
        salida = subprocess.run(
            [node, str(CARGAR_TEST_GS)],
            input=json.dumps({"funcion": funcion, "args": list(args)}),
            capture_output=True, check=True, cwd=RAIZ, encoding="utf-8",
        )
        return json.loads(salida.stdout)

    return correr


ESPERADOS_PREDICCION = RAIZ / "tools" / "paridad" / "esperados-prediccion.js"


@pytest.fixture(scope="session")
def legacy_prediccion() -> Callable[[list[dict[str, Any]]], list[Any]]:
    """Corre la predicción antigua (``Prediccion.gs``) sobre varios escenarios (Sesión 14a).

    Cada escenario es ``{"datos": {"mallas", "alumnos", "horario"}, "guardados": texto|None,
    "replicas": n}``; devuelve, por escenario, lo que da ``simular`` de
    ``tools/paridad/esperados-prediccion.js`` (lectura, max_real, pares y réplicas) o
    ``{"error": mensaje}``. Todos en un solo proceso de Node.
    """
    node = _node()

    def correr(escenarios: list[dict[str, Any]]) -> list[Any]:
        programa = (
            f"const E = require({json.dumps(str(ESPERADOS_PREDICCION))});"
            "let t = ''; process.stdin.on('data', d => t += d).on('end', () => {"
            "const xs = JSON.parse(t);"
            "process.stdout.write(JSON.stringify(xs.map(x => E.simular(x.datos, x.guardados, x.replicas))));});"
        )
        salida = subprocess.run([node, "-e", programa], input=json.dumps(escenarios, ensure_ascii=False),
                                capture_output=True, cwd=RAIZ, encoding="utf-8")
        if salida.returncode != 0:
            raise RuntimeError("Node falló:\n" + salida.stderr[-3000:])
        return json.loads(salida.stdout)

    return correr


@pytest.fixture(scope="session")
def legacy_prediccion_expr() -> Callable[..., Any]:
    """Evalúa ``expresion`` en ``Prediccion.gs`` con ``globales`` (JSON) como variables globales."""
    node = _node()
    cargar = RAIZ / "tools" / "paridad" / "cargar-prediccion.js"

    def evaluar(expresion: str, **globales: Any) -> Any:
        programa = (
            f"const p = require({json.dumps(str(cargar))}); const c = p.cargarPrediccion();"
            f"Object.assign(c, JSON.parse({json.dumps(json.dumps(globales, ensure_ascii=False))}));"
            f"const r = p.evaluar(c, {json.dumps(expresion)});"
            "process.stdout.write(JSON.stringify(r === undefined ? null : r));"
        )
        salida = subprocess.run([node, "-"], input=programa, capture_output=True, cwd=RAIZ, encoding="utf-8")
        if salida.returncode != 0:
            raise RuntimeError("Node falló:\n" + salida.stderr[-3000:])
        return json.loads(salida.stdout)

    return evaluar


@pytest.fixture(scope="session")
def legacy_ejecutar_prediccion() -> Callable[..., Any]:
    """Corre ``ejecutarPrediccion_`` completo sobre hojas falsas (revisión de la 14b).

    ``(mallas, alumnos, grilla, guardados)`` son las filas de MALLAS, ALUMNOS y
    HorariosYSalas y el texto guardado (o ``None``). PREDICCION es ``hojaEscribible`` de
    ``tools/paridad/cargar-prediccion.js``, que lanza como Sheets con un rango de 0 filas.
    Devuelve ``{"texto", "asignaciones", "totales", "matriz", "logger"}`` (lo escrito en
    A:B, G:K y desde L3, con ``NaN`` como ``null``) o ``{"error": mensaje}``.
    """
    node = _node()
    cargar = RAIZ / "tools" / "paridad" / "cargar-prediccion.js"

    def correr(mallas: Any, alumnos: Any, grilla: Any, guardados: str | None) -> Any:
        programa = (
            f"const p = require({json.dumps(str(cargar))});"
            "let t = ''; process.stdin.on('data', d => t += d).on('end', () => {"
            "const x = JSON.parse(t); const salida = p.hojaEscribible('PREDICCION');"
            "const hojas = { MALLAS: p.hojaFalsa('MALLAS', x.mallas), ALUMNOS: p.hojaFalsa('ALUMNOS', x.alumnos),"
            " HorariosYSalas: p.hojaFalsa('HorariosYSalas', x.grilla), PREDICCION: salida };"
            "let r; try { const c = p.cargarPrediccion({ guardados: x.guardados, hojas });"
            " const texto = p.evaluar(c, 'ejecutarPrediccion_()');"
            " const w = (f, col) => salida.__escrituras.find((x) => x.fila === f && x.columna === col).valores;"
            " r = { texto, asignaciones: w(2, 1), totales: w(3, 7), matriz: w(3, 12), logger: c.__registroLogger };"
            "} catch (e) { r = { error: String(e.message) }; }"
            "process.stdout.write(JSON.stringify(r));});"
        )
        entrada = {"mallas": mallas, "alumnos": alumnos, "grilla": grilla, "guardados": guardados}
        salida = subprocess.run([node, "-e", programa], input=json.dumps(entrada, ensure_ascii=False),
                                capture_output=True, cwd=RAIZ, encoding="utf-8")
        if salida.returncode != 0:
            raise RuntimeError("Node falló:\n" + salida.stderr[-3000:])
        return json.loads(salida.stdout)

    return correr
