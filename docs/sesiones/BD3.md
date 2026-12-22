# BD3 · Consola SQL de solo lectura

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/historico/`.
- **Depende de:** BD1, 13d.
- **Lee antes:** «Qué dejó» de BD1 y de la 13d; ARQUITECTURA «Base histórica (A19)», A7 y A15; `docs/sesiones/despliegue.md` (el tope de 100 s).

## Encargo

**Qué hace.** Una ruta, bajo `/historico`, que recibe una consulta SQL de un administrador y devuelve las filas. Solo lee, y solo `datos.db`. El backend ya llama «consultas» a las del escenario (`escenarios/rutas_consultas.py`): no uses ese nombre.

Una segunda ruta, con el mismo permiso, entrega **el esquema**: vistas, columnas, qué es cada una y la unidad de cada cifra. La usan la 16l y la BD5. La consola niega `PRAGMA` y SQLite no guarda la unidad de una columna, así que sale de una descripción escrita junto al esquema de la BD1, sin valores de ejemplo.

**Quién entra.** Solo administradores (A7). Sin sesión iniciada, 401; con una cuenta de lector, 403. El resultado puede traer el RUT de los alumnos (V-26): las filas no se escriben en ningún registro. Hasta la 13d no hay con qué comprobarlo: por eso depende de ella.

**Reglas ya comprobadas** (experimentos del 2026-12-21 y del 2026-12-22, Python 3.13):

- «Solo las vistas, no las tablas» **no** se puede garantizar con el autorizador de SQLite: recibe el nombre de la vista en el quinto argumento, un CTE con el mismo nombre que una vista la suplanta, y un `count(*)` sobre una vista llega con ese argumento vacío. La seguridad es que `datos.db` no contenga nada que un administrador no pueda ver entero (A19). Las vistas son una comodidad.
- Ni `mode=ro` ni `PRAGMA query_only` bloquean `ATTACH`; `query_only` se apaga con otro `PRAGMA`, y con `mode=ro` se pueden crear tablas temporales. Sí bloquean: `setlimit(SQLITE_LIMIT_ATTACHED, 0)` y una lista blanca en el autorizador (`SELECT`, lectura y las funciones permitidas) que rechace `PRAGMA`, `ATTACH`, toda creación, también temporal, y lo demás. El autorizador decide por tabla y columna, nunca por el quinto argumento.
- Tope de tiempo con `set_progress_handler`, muy por debajo de los 100 s en que la dirección pública corta un pedido. Tope de filas aparte, con `fetchmany`: el de tiempo no limita las filas. Y un tope de tamaño por celda, `setlimit(SQLITE_LIMIT_LENGTH, …)`: con los otros dos puestos, `SELECT zeroblob(500000000)` devolvió 500 MB en una fila y en menos de un segundo (revisión del 2026-12-22, Python 3.13).
- Un solo proceso: una conexión por pedido y ruta `def`, para que una consulta larga no detenga a los demás.

**Fuera de alcance.** Guardar consultas (BD4), la IA (BD5) y la pantalla (16l).

**Cierre.** Pruebas con datos inventados, una por cada intento: un CTE con el nombre de una vista, `count(*)`, `sqlite_master`, `pragma_table_info()`, `ATTACH`, una tabla temporal, un `PRAGMA` que apague el modo de lectura, un CTE recursivo sin fin, el tope de filas, el de tamaño (`zeroblob`), 401, 403, y que la consola no vea `app.db`. Además, que el esquema describa todas las columnas que existen en la base.
