# backend/

- `motor/`: lógica pura. No importa FastAPI, no lee archivos, no usa variables globales con estado. Cada función recibe datos y devuelve datos.
- `app/`: FastAPI. Importación de archivos, escenarios en memoria por id y traducción HTTP ⇄ motor. Sin reglas de negocio.
- `tests/`: pytest. Las pruebas de paridad leen los resultados esperados de `tools/paridad/esperados/` y exigen igualdad exacta, no aproximada.

## Convenciones
- Python 3.12 o superior (`requires-python = ">=3.12"` en `pyproject.toml`; el equipo usa 3.13), tipado con anotaciones y `dataclasses` para las entidades de HANDOFF v2, «Entidades del dominio».
- Nombres en español, como en el dominio (paralelo, bloque, fotografia). Cada función portada lleva en su docstring el origen: `Origen: PF_Todo.gs › pfVentana_`.
- Los ids de bloque son enteros 0–34 (`día·7 + bloque`).
- Números aleatorios: solo con `mulberry32(semilla)` del motor; nunca `random`.
- Redondeo: usa las funciones de `formato.py`, no `round`.

[Actualizar con los comandos exactos al crear el proyecto.]
