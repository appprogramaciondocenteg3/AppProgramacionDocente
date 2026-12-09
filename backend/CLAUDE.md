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
- Ya portado: `motor/azar.py` (`mulberry32`), `motor/formato.py` (`fmt`, `miles`, `redondear_js`, `texto_js`, `recortar_js`), `motor/config.py` (`config_por_defecto`), `motor/catalogo.py` (`texto`, `normalizar_paralelo`, `curso_desde_paralelo`, `es_externo`, `normalizar_curso`).
- Al portar código que usa `length`, `slice` o `trim()` de JS, usa `recortar_js` y los auxiliares UTF-16 de `catalogo.py` (`_largo_js`, `_cortar_js`; si otro módulo los necesita, muévelos a `formato.py`): `len()` y `str.strip()` de Python no dan lo mismo.
