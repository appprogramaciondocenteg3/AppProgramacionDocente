# backend/

- `motor/`: lógica pura. No importa FastAPI, no lee archivos, no usa variables globales con estado. Cada función recibe datos y devuelve datos.
- `app/`: FastAPI. Importación de archivos, escenarios en memoria por id y traducción HTTP ⇄ motor. Sin reglas de negocio.
- `tests/`: pytest. Las pruebas de paridad leen los resultados esperados de `tools/paridad/esperados/` y exigen igualdad exacta, no aproximada.

## Convenciones
- Python 3.12 o superior, tipado con anotaciones y `dataclasses` para las entidades de HANDOFF §4.2.
- Nombres en español, como en el dominio (paralelo, bloque, fotografia). Cada función portada lleva en su docstring el origen: `Origen: PF_Todo.gs › pfVentana_`.
- Los ids de bloque son enteros 0–34 (`día·7 + bloque`).
- Números aleatorios: solo con `mulberry32(semilla)` del motor; nunca `random`.
- Redondeo: usa las funciones de `formato.py`, no `round`.

## Comandos (desde backend/)
- Entorno (una vez): `python -m venv .venv` y `.venv/Scripts/python -m pip install -e ".[dev]"` (en Linux/macOS, `.venv/bin/python`). `.venv/` no se sube.
- Pruebas: `pytest` con el entorno activado, o `.venv/Scripts/python -m pytest`. Las comparaciones en vivo con el código antiguo (fixture `legacy_js`) necesitan `node`; sin él fallan. Para omitirlas a propósito, define `PARIDAD_SIN_NODE=1`.
- Servidor: `.venv/Scripts/python -m uvicorn app.main:app --reload` → `GET /salud`.
- Fixtures de pruebas (`tests/conftest.py`): `esperado("G-01")` lee `tools/paridad/esperados/`; `legacy_js("m.pfFmt_(2.35)")` evalúa una expresión en `PF_Todo.gs` vía `tools/paridad/cargar-legacy.js`.
- Fixtures de pruebas (`tests/apoyo.py`): `pf_fixture()` es `pfFixture_` (datos inventados); `json_js(x)` da el JSON de `JSON.stringify` para comparar con Node **con orden** (`==` entre dicts no mira el orden).
- Ya portado: `motor/azar.py` (`mulberry32`, `barajar`), `motor/formato.py` (`fmt`, `miles`, `redondear_js`, `texto_js`, `recortar_js`, `largo_js`, `cortar_js`, `colapsar_espacios_js`, `orden_utf16_js` para `sort()` sin comparador), `motor/config.py` (`config_por_defecto`), `motor/constantes.py` (días y bloques), `motor/objeto_js.py`, el subpaquete `motor/catalogo/` (normalización, grilla, salas, `construir_catalogo`, ocupación; todo se importa desde `motor.catalogo`), el subpaquete `motor/metricas/` (ventanas, choques, estado, desbalance, FO y distribución; todo desde `motor.metricas`), el subpaquete `motor/fotografia/` (cursos por alumno, `construir_fotografia`, `asignar_alumno`, backtracking, mejora local, PF1 y estimación por fila; todo desde `motor.fotografia`) y el subpaquete `motor/resumen/` (`armar_resumen`, `choques_principales` y el resumen como texto; todo desde `motor.resumen`; sus cifras **ya** están divididas por R). `constantes.etiqueta_bloque(1)` → «Lu 3 - 4». Para sumar a una ocupación sin reordenarla, `catalogo.sumar_ocupacion`; para normalizar las claves de una que llega de fuera, `catalogo.claves_texto`.
- Al portar código que usa `length`, `slice`, `trim()` o `\s` de JS, usa `largo_js`, `cortar_js`, `recortar_js` y `ESPACIO_JS` de `formato.py`: `len()`, `str.strip()` y `\s` de Python no dan lo mismo.
- Al portar código con objetos de JS (`x in obj`, `obj[k] || 0`, `for…in`, `JSON.stringify`, `sort` con un comparador), usa `objeto_js.py`: claves del prototipo (`en_objeto`, `leer`), orden de claves (`ordenar_claves`), `for…in` sobre un valor de la configuración (`pares_for_in`) y `ordenar_numeros`. Las claves de esos dicts son **siempre texto** (`clave_js`: `5` y `"5"` son la misma clave en JS); solo los dicts de ids de bloque y de columnas (`ids_bloques`, `columnas_replica`) usan `int`. Ver SPEC catalogo-grilla, «Convención de claves». Ejemplo: con `pf_fixture()`, `cat["bloquesPorParalelo"]["ICI2222-01"]` → `[1]` (paralelo como texto, ids `int`); `ids_bloques(["Ju 7 - 8"])` → `{24: True}`, que se consulta con `24 in protegidos`, nunca con `"24"`: si el id llega como texto desde la API, conviértelo con `int` antes de llamar al motor. Un dict que llega de fuera (ocupación) se normaliza con `clave_js`.
- Números de JS: `Math.pow(x, 2)` es `x * x`; para otro exponente usa `metricas.pow_js` (casos especiales de JS; con exponente distinto de 1 y 2 puede diferir 1 ulp de V8). Un float entero de más de 17 cifras se escribe distinto en `json_js` y en JS aunque sea el mismo double: compáralo leyendo los dos JSON como flotantes (ver `tests/test_metricas_fo.py › _canon`).
- `sort` con un comparador: `objeto_js.ordenar_v8(lista, comparador, total=…)` (el algoritmo de `ordenar_numeros` con cualquier comparador); `slice(0, n)` de una lista: `cortar_lista_js`.
- `ordenar_numeros` con `NaN` fija el orden de V8 14.6 (Node 26): con `NaN` el estándar no lo define y Node 22 da otro. Las pruebas en vivo con Node solo deben comparar casos con resultado definido por el estándar; lo que dependa de la versión de V8 va como valor esperado escrito en la prueba (SPEC catalogo-grilla, H8).
