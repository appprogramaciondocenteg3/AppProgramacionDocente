# RC5 · Profesor por actividad

- **Tipo:** Regla confirmada (V-10). **Módulo:** `recursos.py` (o un módulo nuevo: `recursos.py` ya tiene 386 líneas tras la RC1b).
- **Depende de:** nada.
- **Lee antes:** HANDOFF R-PRO-02 y V-10; specs/vigencia-recursos, punto 2.

## Encargo

- **Alcance:** `profesores_por_actividad`: la regla antigua «A, B» da un valor deducido y corregible; una tabla (la de la hoja «ProfesoresPorActividad») manda si viene. Corregir el profesor de una actividad como Cambio con deshacer. Lista de casos dudosos para el informe de importación.
- **Ojo (RC1b):** `paralelos_con_taller` recibe el modo como `normalizacion=` (`construir_recursos` lo lee del catálogo con `normalizacion_de`); `profesor_del_paralelo` no lo necesita (revisión RC1b, H5). Lo nuevo de la RC5 que compare ids de paralelo usa el mismo modo. `tests/test_llamados_con_modo.py` falla si queda un llamado a las cuatro funciones sin modo o uno a una función con `normalizacion=` sin ese argumento.
- **Desde la decisión del equipo del 2026-12-17** (specs/movimientos-confirmados, pregunta 5): al mover una clase sin profesor no se revisa ningún profesor supuesto. Por eso, corregir o asignar el profesor de una actividad debe revisar que no quede con dos clases a la vez (V-07): si queda, no se aplica.
- **Cierre:** casos a mano; `construir_recursos` sin la tabla sigue igual a Node.

## Qué dejó

- `backend/motor/profesor_actividad.py` (nuevo): `tabla_desde_hoja` (filas de la 13a → tabla con origen `"hoja"`, paralelos leídos con el modo del catálogo), `profesores_por_actividad` (`{paralelo: {actividad: {profesores, origen}}}`, origen `deducida`/`hoja`/`editada`) y `casos_dudosos` (`mas_de_dos_nombres`, `varios_sin_taller`, `textos_distintos`, `tabla_sin_clases`). La tabla guarda solo lo que no es deducido y manda por paralelo y actividad [PROP].
- `construir_recursos(..., tabla=None)`: con la tabla, `profesores` de las clases que nombra sale de ella; sin la tabla (o vacía), igual que Node. `recursos.py` queda en 393 líneas.
- `backend/motor/cambios/profesores.py` (nuevo): `corregir_profesor(trabajo, config, paralelo, actividad, profesores)`, un Cambio `tipo: "profesor"` con deshacer, que vive en `trabajo["profesoresPorActividad"]` (no toca la grilla). Lanza `ProfesorBloqueado` (`codigo="ocupado"`, `profesor`, `bloque`, `paralelos`) si deja a un profesor con dos clases a la vez (V-07). `contexto_de_trabajo` y `deshacer` leen y devuelven esa clave; sin ella, como antes.
- Verificado: 12 casos a mano (specs/profesor-actividad, «Criterios de aceptación») en `tests/test_profesor_actividad.py`; suite completa en verde, sin tocar ninguna prueba ni esperado.

## Para las siguientes

- **Para la 13f:** al importar, `trabajo["profesoresPorActividad"] = tabla_desde_hoja(datos.profesores_por_actividad, normalizacion_de(catalogo))` si vino la hoja (si no, sin la clave); los casos dudosos son `casos_dudosos(catalogo, config["horasMallas"], tabla)`; para leer, `profesores_por_actividad(catalogo, config["horasMallas"], tabla)`; para corregir, `cambios.corregir_profesor`, y `ProfesorBloqueado` es el bloqueo que responde. Los recursos del escenario (`app/escenarios/modelo.py`) hoy no pasan la tabla a `construir_recursos`: hay que pasársela para que sugerencias, simulación y diagnósticos la vean. Pregunta 3 del SPEC: el aviso de «no disponible» al corregir lo arma la API con `puede_en_bloque`.
- **Para la RC6:** el profesor de cada actividad sale de `profesores_por_actividad` (o de `entradasPorParalelo[p][i]["profesores"]` de los recursos con la tabla); las ayudantías de la hoja quedan en la tabla pero no atan al profesor (pregunta 2 del SPEC).
- **Para la 13c y la 13c2:** el Cambio `tipo: "profesor"` no toca la grilla (`celdas: []` en su deshacer); guardar y exportar tiene que sacar la tabla de `trabajo["profesoresPorActividad"]`. `invertir_profesores` cambia la celda Profesores: solo se nota en lo que sigue deducido.

## Preguntas que deja

- specs/profesor-actividad, pregunta 1 (Ignacio): si la hoja trae solo algunas actividades de un paralelo, ¿las demás siguen deducidas? No frena.
- specs/profesor-actividad, pregunta 2 (Ignacio): ¿una ayudantía de la hoja tiene profesor que cuente? Puede tocar a la RC6.
- specs/profesor-actividad, pregunta 3 (equipo): ¿avisar «no disponible» al corregir? No frena.
- specs/profesor-actividad, pregunta 4 (equipo): ¿bloquear una corrección que mantiene un choque importado? No frena.
