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

[Actualizar con los comandos exactos al crear el proyecto.]
