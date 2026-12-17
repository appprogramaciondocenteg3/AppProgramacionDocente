# RC6 · Carga del profesor

- **Tipo:** Regla confirmada (V-19). **Módulo:** `backend/motor/carga.py` (nuevo).
- **Depende de:** RC5.
- **Lee antes:** HANDOFF R-PRO-07 y V-19; specs/vigencia-recursos, punto 3.

## Encargo

- **Alcance:** horas por profesor: bloques de sus actividades por las horas de un bloque (parámetro configurable). Una actividad compartida suma completa a cada profesor. Jerarquizados y asociados igual. Sin actividades fuera de la grilla.
- **Decide el SPEC:** los dos detalles [PROP] de R-PRO-07 (ayudantías y réplicas; laboratorio dividido).
- **Cierre:** casos a mano. Un integrante compara con la fórmula de la planilla real fuera del repositorio y anota solo «coincide» o «difiere en…».

## Qué dejó

- `backend/motor/carga.py` (nuevo): `carga_profesores(catalogo, horas_mallas=None, tabla=None, *, horas_por_bloque)` → `[{profesor, catedra, taller, laboratorio, bloques, horas, paralelos}]`, ordenada por nombre en mayúsculas; y `profesores_de_entrada`, el profesor de una clase como lo pone `construir_recursos` (tabla de la RC5 si nombra la actividad; si no, «A, B»). Decide el SPEC [PROP]: ayudantías y réplicas no suman; cada `(paralelo, bloque, actividad)` cuenta una vez (laboratorio dividido, B-07); el profesor es el de cada clase, no la unión de la actividad; nombres sin distinguir mayúsculas.
- `horas_por_bloque` es obligatorio y sin valor por defecto (`ValueError` si no es un número mayor que cero): Ignacio no dio el valor (pregunta 1 del SPEC).
- Verificado: 9 casos a mano (specs/carga-profesor, «Criterios de aceptación») en `tests/test_carga.py`; suite completa en verde, sin tocar ninguna prueba ni esperado. No cambia nada de lo portado.
- Comparación con la fórmula de la planilla (2026-12-17, copia anonimizada, fuera del repositorio): **difiere**, como se espera de la regla confirmada. La planilla cuenta paralelos y los reparte entre sus profesores; la app cuenta horas y suma completo. Coincide en a quién se le cuenta cada paralelo. Detalle en specs/carga-profesor, «Verificación de punta a punta».
- Revisión independiente (2026-12-17; specs/carga-profesor, «Revisión»): `horas_por_bloque` infinito también da `ValueError`. Quedan dos preguntas nuevas para Ignacio (R1: con textos distintos en las clases de una actividad, ¿cada profesor suma solo su clase o toda la actividad?; R5: la tabla no dará los números de la planilla, ¿quiere ver además los paralelos repartidos?) y un aviso para la 13f (R3: armar el catálogo con la configuración del escenario, para que las reservas no sumen).

## Para las siguientes

- **Para la 13f:** `carga_profesores(construir_catalogo(trabajo["grilla"], config), config["horasMallas"], trabajo.get("profesoresPorActividad"), horas_por_bloque=…)`. El valor de `horas_por_bloque` lo pone la API (propuesta: una clave de la configuración, fuera de `config_por_defecto()` hasta que Ignacio lo diga); la sigla y el tipo (jerarquizado o asociado) se agregan con `recursos.sigla_de_profesor`, porque se calculan igual. `horas` viene sin redondear.
- **Para la 16i:** cada fila trae `paralelos` para mostrar de dónde sale la cifra; un profesor sin clases que sumen no viene.

## Preguntas que deja

- specs/carga-profesor, pregunta 1 (Ignacio): ¿cuántas horas vale un bloque? Frena a la 13f solo para el valor inicial.
- specs/carga-profesor, pregunta 2 (Ignacio): un profesor en dos paralelos del mismo bloque, ¿suma uno o dos? No frena.
- specs/carga-profesor, pregunta 3 (Ignacio): ¿cuentan las clases de asignaturas que el filtro deja fuera del semestre? No frena.
- specs/carga-profesor, pregunta 4 (equipo): ¿se juntan nombres parecidos («José» y «Jose»)? No frena.
