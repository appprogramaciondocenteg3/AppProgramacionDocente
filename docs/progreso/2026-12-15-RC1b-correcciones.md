# 2026-12-15 · Samuel · sesion-rc1b-modo-corregido-motor (correcciones de código de la revisión RC1b)
El equipo aprobó los cambios de código de H1, H2 y H5 de la revisión (entrada de abajo). Solo `backend/motor/recursos.py` y las dos pruebas de la RC1b; `legacy/`, `backend/app/`, `tools/paridad/esperados/` y `normalizacion.py` sin tocar.
- Hecho:
  - **H1:** tres pruebas nuevas en `tests/test_modo_corregido_motor.py` (39): `revisar_horas` con paralelos de CursosYProfes y `tabla_horarios` con paralelos sin horario y por profesor, en `"v09"` y en antiguo.
  - **H2:** `tests/test_llamados_con_modo.py` (68) resuelve los alias de import, marca `getattr` y revisa las 7 funciones con `normalizacion=` (`CON_NORMALIZACION`, que debe coincidir con las firmas del motor). No confunde un parámetro con la función (`texto_paralelo` de texto en `cambios/pendientes.py` y `simulacion.py`) y exceptúa `cambios/grilla.texto_paralelo`, que es otra función.
  - **H5:** `recursos.profesor_del_paralelo` ya no recibe `normalizacion=` (no cambiaba el resultado); pasa `NORMALIZACION_ANTIGUA` explícito, con el porqué en el docstring. `recursos.py`: 388 líneas.
  - Docs: SPEC (hallazgos «Aplicado», tabla de parámetros, criterio 7, entrega), HOJA-DE-RUTA (estado RC1b y nota de la RC5), `CLAUDE.md` y `backend/CLAUDE.md`.
- Verificado: `python -m pytest` (motor del worktree): **1123 pruebas pasan** (1115 + 3 de H1 + 5 del detector). Mutaciones en una copia aparte: las tres de H1 ahora hacen fallar una prueba, y quitar un `normalizacion=` del motor (`codigo_tabla` en `tabla_horarios`, `choques_principales` en `armar_resumen`) hace fallar la prueba de llamados.
- Sigue: commit de la RC1b (con la revisión) y PR. E5 va a la 13a.
- Bloqueado: nada.
