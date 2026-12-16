# 2026-12-14 · Felipe (revisión independiente de la Sesión RC1)
Revisión de `git diff origin/main...origin/sesion-rc1-normalizacion-corregida`. `legacy/`, `tools/paridad/esperados/` y `tests/test_catalogo.py` no cambian.
- Hecho:
  - Modo antiguo: las cuatro funciones de main, las de la rama (sin `modo` y con `"antiguo"`) y `PF_Todo.gs` en Node coinciden en 3070 entradas (70 casos límite a mano y 3000 al azar). Sin diferencias.
  - Modo `"v09"`: las tablas del SPEC recalculadas a mano coinciden con el código; fuera del SPEC solo difiere lo que piden B-01…B-03 o el [PROP] del último guion, salvo los casos de H4.
  - Hallazgos H1 a H7 en la sección «Revisión» de specs/normalizacion-corregida. Corregidos: H1 (E1 contaba «unos 30» llamados y omitía `normalizar_paralelo` y `normalizar_curso`: son 39; corregido en el SPEC, CLAUDE.md y la HOJA-DE-RUTA), H2 (marcas [PROP] en HANDOFF R-NOR-02 y 03), H3 (`es_externo` en `"v09"` rechaza un texto como `servicio`, con prueba), H5 (fila y prueba de paralelos de 4 o más caracteres), H6 (líneas de `normalizacion.py`). Pregunta nueva I5 para Ignacio (H4). H7 anotado sin cambio.
  - INVENTARIO y ARQUITECTURA: de acuerdo con el código; sin cambios.
- Verificado (Linux, Python 3.13, Node 22.23.5):
  - `cd backend && .venv/bin/python -m pytest`: 951 pruebas pasan (948 + 3 de la revisión).
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `generar-esperados.js`: sin cambios. `comparar-handoff.js`: 112/112. `git diff --stat origin/main -- legacy tools/paridad/esperados backend/tests/test_catalogo.py`: vacío.
- Sigue: **13a**, tras las respuestas del equipo a E1 (ahora con la lista completa de llamados), E2 y V-02. Para Ignacio: I1 a I5.
- Bloqueado: nada nuevo.
