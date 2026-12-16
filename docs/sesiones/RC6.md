# RC6 · Carga del profesor

- **Tipo:** Regla confirmada (V-19). **Módulo:** `backend/motor/carga.py` (nuevo).
- **Depende de:** RC5.
- **Lee antes:** HANDOFF R-PRO-07 y V-19; specs/vigencia-recursos, punto 3.

## Encargo

- **Alcance:** horas por profesor: bloques de sus actividades por las horas de un bloque (parámetro configurable). Una actividad compartida suma completa a cada profesor. Jerarquizados y asociados igual. Sin actividades fuera de la grilla.
- **Decide el SPEC:** los dos detalles [PROP] de R-PRO-07 (ayudantías y réplicas; laboratorio dividido).
- **Cierre:** casos a mano. Un integrante compara con la fórmula de la planilla real fuera del repositorio y anota solo «coincide» o «difiere en…».
