# 2026-12-09 · Felipe · decisiones-ignacio-2026-12-09
- Hecho: se anotaron las respuestas de Ignacio del 2026-12-09.
  - **Despliegue (antes D1, HANDOFF V-15 parcial):** FastAPI en un servidor propio entregado al equipo; los datos de acceso están pendientes. ARQUITECTURA A5. Queda abierto D5 (dónde se publica el frontend).
  - **Alcance (V-05) y predicción (V-04): se migra todo, A–G.** C y F se migran como su equivalente web. G se migra como importación: los datos reales de `test.gs` nunca entran al repositorio. ARQUITECTURA A6, con `prediccion.py` y `fo.py` agregados a los módulos.
  - HANDOFF §2.2, §12 y §13 actualizados. ARQUITECTURA ahora cita §13 en vez de §9.
  - INVENTARIO: las 84 filas en «decisión pendiente» (Prediccion, ParametrosPrediccion, evaluar_fo, ConfiguracionFO, copiarCursosAProfes y test.gs) pasan a `pendiente` o `pendiente (UI)`. Resumen: 281 del motor o la API, 168 de interfaz, 0 por decidir. `tools/generar_inventario.py` cambió igual, para que regenerarlo no deshaga los estados.
- Verificado: no queda ninguna fila «decisión pendiente (HANDOFF …)» en el INVENTARIO y los conteos del resumen coinciden con las filas.
- Sigue: Sesión 3, esqueleto de `backend/` más `config.py`, `formato.py` y `mulberry32` (G-01, G-03). Cuando lleguen los datos del servidor, anotarlos fuera del repositorio y decidir D5.
- Bloqueado: importación (V-01…V-03). Siguen abiertas las preguntas de reglas V-06…V-12 y V-16; ninguna frena el motor.
