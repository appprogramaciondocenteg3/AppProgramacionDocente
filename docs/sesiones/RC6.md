# RC6 · Carga del profesor

- **Tipo:** Regla confirmada (V-19). **Módulo:** `backend/motor/carga.py` (nuevo).
- **Depende de:** RC5.
- **Lee antes:** HANDOFF R-PRO-07 y V-19; specs/vigencia-recursos, punto 3; «Qué dejó» y «Para la RC6» de `docs/sesiones/RC5.md`.

## Encargo

- **Alcance:** horas por profesor: bloques de sus actividades por las horas de un bloque (parámetro configurable). Una actividad compartida suma completa a cada profesor. Jerarquizados y asociados igual. Sin actividades fuera de la grilla.
- **Decide el SPEC:** los dos detalles [PROP] de R-PRO-07 (ayudantías y réplicas; laboratorio dividido). Las ayudantías que trae la hoja «ProfesoresPorActividad» quedan en la tabla de la RC5 pero no atan al profesor: si cuentan para la carga está preguntado a Ignacio (specs/profesor-actividad, pregunta 2) y no frena; sigue la propuesta de V-19 (no cuentan).
- **Desde la RC5:** el profesor de cada actividad sale de `profesor_actividad.profesores_por_actividad` (con la tabla, si viene), no del texto «A, B»: así la carga cuenta las correcciones.
- **Cierre:** casos a mano. Un integrante compara con la fórmula de la planilla real fuera del repositorio y anota solo «coincide» o «difiere en…».
