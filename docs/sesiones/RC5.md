# RC5 · Profesor por actividad

- **Tipo:** Regla confirmada (V-10). **Módulo:** `recursos.py` (o un módulo nuevo: `recursos.py` ya tiene 386 líneas tras la RC1b).
- **Depende de:** nada.
- **Lee antes:** HANDOFF R-PRO-02 y V-10; specs/vigencia-recursos, punto 2.

## Encargo

- **Alcance:** `profesores_por_actividad`: la regla antigua «A, B» da un valor deducido y corregible; una tabla (la de la hoja «ProfesoresPorActividad») manda si viene. Corregir el profesor de una actividad como Cambio con deshacer. Lista de casos dudosos para el informe de importación.
- **Ojo (RC1b):** `paralelos_con_taller` recibe el modo como `normalizacion=` (`construir_recursos` lo lee del catálogo con `normalizacion_de`); `profesor_del_paralelo` no lo necesita (revisión RC1b, H5). Lo nuevo de la RC5 que compare ids de paralelo usa el mismo modo. `tests/test_llamados_con_modo.py` falla si queda un llamado a las cuatro funciones sin modo o uno a una función con `normalizacion=` sin ese argumento.
- **Desde la decisión del equipo del 2026-12-17** (specs/movimientos-confirmados, pregunta 5): al mover una clase sin profesor no se revisa ningún profesor supuesto. Por eso, corregir o asignar el profesor de una actividad debe revisar que no quede con dos clases a la vez (V-07): si queda, no se aplica.
- **Cierre:** casos a mano; `construir_recursos` sin la tabla sigue igual a Node.
