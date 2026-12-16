# RC1b · Modo corregido en todo el motor

## Encargo

- **Tipo:** Regla confirmada (V-09; decisión del equipo sobre E1, 2026-12-15). **Módulos:** `catalogo/construccion.py`, `fotografia/`, `diagnosticos/`, `movimientos/`, `resumen/`, `exportar/`, `cambios/`, `recursos.py` y `vigencia.py`.
- **Alcance:** que el modo `"v09"` de la RC1 llegue de punta a punta. Pasar el modo, el conjunto `servicio` y la lista `siglas_con_guion` a `construir_catalogo` y a los 39 llamados de `normalizar_paralelo`, `curso_desde_paralelo`, `es_externo` y `normalizar_curso` fuera de `normalizacion.py` (la lista, archivo por archivo, está en la pregunta E1 de specs/normalizacion-corregida). Los que comparan un id leído de la grilla con un id guardado usan todos el mismo modo. Sumar el modo a la huella de vigencia (`huella_config_foto`). El modo antiguo sigue por defecto en cada función (A10).
- **No incluye:** cambiar lo que hace el modo `"v09"` (eso fue la RC1), las preguntas I1 a I5 (esperan a Ignacio) ni nada de `backend/app/`.
- **Decide el SPEC:** cómo viaja el modo (un parámetro en cada función o un dato del catálogo que las demás leen); quién captura `ParaleloInvalido` cuando lo lanza `normalizar_curso` con un token de la matrícula en `fotografia/asignacion.py` (la predicción o la fotografía) y cómo se informa (V-03: nada se ignora en silencio).
- **Lee antes:** specs/normalizacion-corregida (regla 1, pregunta E1 y hallazgo H1 de la revisión); HANDOFF R-NOR-01 a 03, B-01 a B-03 y V-09; ARQUITECTURA A10; «Trampas conocidas» de `CLAUDE.md`.
- **Cierre:** casos a mano de punta a punta sobre una grilla inventada con `FIN100-14-01`, `IER010-100` y `MAT1002-X`: catálogo, fotografía, diagnósticos, movimientos y exportar dan en `"v09"` los mismos ids y asignaturas. Una prueba que falle si queda un llamado a las cuatro funciones sin modo fuera de `normalizacion.py`. Todas las pruebas de paridad y `tools/paridad/esperados/` sin cambios. Al cerrar, actualizar «Trampas conocidas» de `CLAUDE.md`.

## Qué dejó

- **Estado:** Hecha (2026-12-14). SPEC: specs/modo-corregido-motor. El modo viaja en la configuración del escenario (`modoNormalizacion`, `siglasConGuion`; ausentes = antiguo) y el catálogo registra con qué se armó (`catalogo["normalizacion"]`, con el conjunto `servicio`); las celdas `FIN100-1401` de la grilla van a `catalogo["invalidas"]` y las de la matrícula, a `fotografia.siglas_invalidas`. La huella de vigencia suma el modo. Preguntas nuevas: I6 (Ignacio), E3 y E4 (equipo). Revisión independiente hecha el 2026-12-14 (H1 a H6 en el SPEC): sin fallas de paridad ni de coherencia; pregunta nueva E5; los cambios de código de H1, H2 y H5 (tres pruebas que faltaban, el detector de llamados sin modo ampliado, un parámetro sin efecto quitado) ya están aplicados.
