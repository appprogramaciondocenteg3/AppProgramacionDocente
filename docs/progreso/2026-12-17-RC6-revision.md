# 2026-12-17 · Felipe Aguilera · claude/sweet-cerf-c32mvw (revisión independiente de la Sesión RC6)
Cambian `backend/motor/carga.py` (una validación), `backend/tests/test_carga.py` (una prueba y un valor más), el SPEC (sección «Revisión»), la fila RC6 del tablero, «Qué dejó» de la ficha RC6 y la fila de `carga.py` en `docs/ARQUITECTURA.md`. No cambian lo portado, `tools/` ni `legacy/`. SPEC en specs/carga-profesor.
- Hecho: revisión del cambio contra el criterio de cierre de la ficha. Dos correcciones menores y una prueba más (C1 a C3) y cinco observaciones (R1 a R5) en el SPEC; ninguna frena.
  - El profesor de cada clase sale de la RC5: la carga es igual a contar los `profesores` de `construir_recursos` con la tabla.
  - Una actividad compartida suma todos sus bloques a cada profesor, sin dividir.
  - Las pruebas usan solo datos inventados, y ningún archivo de `tools/paridad/esperados/` (ni de `tools/` o `legacy/`) cambia.
  - Corregido: `horas_por_bloque` infinito ahora da `ValueError`; `ARQUITECTURA.md` tenía dos filas de `carga.py`.
  - Comparación con la fórmula de la planilla (copia anonimizada del Drive, fuera del repositorio; segundo commit): difiere en la unidad (paralelos contra horas) y en las compartidas (la planilla reparte), como se espera de la regla confirmada; coincide en a quién se le cuenta cada paralelo. Resultado en el SPEC, «Verificación de punta a punta».
- Verificado (Linux, Python 3.13, Node 22.23): `pytest`, **1697 pasan y 1 se salta** (la copia real; 1695 antes de la revisión); fuera del repositorio, 3000 grillas inventadas comparadas con los recursos de la RC5 y casos límite; `tools/revisar_documentos.py` sin nada por corregir.
- Sigue: fusionar el PR de la RC6; la planificación pasa a `PREGUNTAS.md` las preguntas nuevas (R1: textos distintos en las clases de una actividad; R5: avisar a Ignacio que la tabla no dará los números de la planilla). Después, la 13f.
- Bloqueado: nada. Sin comprobar: el valor de las horas por bloque (la fórmula de la planilla no lo usa; pregunta 1 del SPEC), Windows y Node 26.
