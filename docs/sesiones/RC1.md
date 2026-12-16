# RC1 · Normalización corregida

## Encargo

- **Tipo:** Regla confirmada (V-09). **Módulo:** `catalogo/normalizacion.py`.
- **Alcance:** modo corregido de la normalización. B-01: `FIN100-14` es una asignatura y su paralelo se escribe `FIN100-14-01`; `FIN100-1401` es un error de datos (el motor lo marca; la importación salta esa clase y avisa). B-02: `IER010-100` es la asignatura `IER010`, paralelo 100. B-03: `MAT1002-X` es el paralelo 01 y conserva la marca de servicio.
- **Decide el SPEC:** los tres puntos [PROP] anotados en specs/catalogo-normalizacion («Decisión de Ignacio del 2026-12-14»). La pregunta del equipo sobre el modo antiguo la respondió el equipo el 2026-12-14 (HANDOFF §13, V-09).
- **Lee antes:** HANDOFF R-NOR-01 a 03, B-01 a B-03 y V-09; specs/catalogo-normalizacion.
- **Cierre:** casos a mano; G-03 y runTestsPF sin cambios en el modo antiguo. Al cerrar, actualizar «Trampas conocidas» de `CLAUDE.md`.

## Qué dejó

- **Estado:** Hecha (2026-12-14). SPEC: specs/normalizacion-corregida. Modo `"v09"` en `normalizacion.py`; el antiguo sigue por defecto. Quedan las preguntas I1 a I5 (Ignacio) de ese SPEC; E1 y E2 las respondió el equipo el 2026-12-15 (E1 es la Sesión RC1b, hecha el 2026-12-14). Revisión independiente hecha el 2026-12-14 (H1 a H7 en el SPEC).
