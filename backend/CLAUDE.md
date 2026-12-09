# backend/

Arquitectura hexagonal: `app → motor.aplicacion → motor.dominio`, nunca al revés (ver `docs/ARQUITECTURA.md`).

- `motor/dominio/`: lógica pura portada desde legacy/. Solo biblioteca estándar: no importa FastAPI ni bibliotecas externas, no lee archivos, no usa variables globales con estado. Cada función recibe datos y devuelve datos.
- `motor/aplicacion/`: casos de uso (uno por clase) y puertos (`Protocol`, lectura y escritura separadas). No lee archivos.
- `app/`: adaptadores. FastAPI (`http/`), importación y exportación con el formato provisional [PROP] (`importacion/`, `exportacion/`), escenarios en memoria por id (`sesion/`) y `contenedor.py`. Sin reglas de negocio.
- `tests/`: pytest. Las pruebas de paridad leen los resultados esperados de `fixtures/esperados/` (generados con `node tools/paridad/generar_esperados.mjs`) y exigen igualdad exacta, no aproximada.

## Convenciones
- Python 3.12 o superior (`requires-python = ">=3.12"` en `pyproject.toml`; el equipo usa 3.13), tipado con anotaciones y `dataclasses` para las entidades de HANDOFF v2, «Entidades del dominio».
- Nombres en español, como en el dominio (paralelo, bloque, fotografia). Cada función portada lleva en su docstring el origen: `Origen: PF_Todo.gs › pfVentana_`.
- Los ids de bloque son enteros 0–34 (`día·7 + bloque`).
- Números aleatorios: solo con `mulberry32(semilla)` de `motor/dominio/azar.py`; nunca `random`.
- Redondeo: usa las funciones de `motor/dominio/formato.py`, no `round`.

## Entorno y comandos (desde backend/)
- Crear el entorno una vez: `python -m venv .venv` y luego `.venv/Scripts/python -m pip install -e ".[dev]"` (en macOS o Linux, `.venv/bin/python`). `.venv` no se sube al repositorio.
- Pruebas, estilo y tipos: `pytest && ruff check . && mypy`, con el entorno activado o anteponiendo `.venv/Scripts/`.
- Servidor: `uvicorn app.main:app --reload`; `GET /salud` responde `{"estado":"ok",...}`.
- `tests/test_dependencias.py` ejecuta import-linter (contratos en `pyproject.toml`) y revisa el código de `motor/`: el dominio solo usa la biblioteca estándar, nada en `motor/` hace E/S ni guarda estado global mutable, y cada módulo tiene menos de 400 líneas.
- Cada puerto tiene una suite de contrato en `tests/contratos/`; todo adaptador que lo implemente la hereda.
